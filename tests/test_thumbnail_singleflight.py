"""Same content in a single process shares a rendition, not authorization or scope."""
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from PIL import Image
import test_asset_thumbs as fixtures
import test_http_security as http


class ThumbnailFlights(unittest.TestCase):
    setUp = fixtures.ThumbnailTests.setUp
    register = fixtures.ThumbnailTests.register

    def run_pair(self, fail_first=False):
        thumbs = fixtures.asset_thumbs
        first = self.register(fixtures.encoded(Image.new("RGB", (81, 53), "green")))
        second = self.register(fixtures.encoded(Image.new("RGB", (81, 53), "green")))
        entered, following = threading.Event(), threading.Event()
        release = threading.Event()
        real_render, real_wait = thumbs.render, threading.Condition.wait
        calls = []
        def render(src, size):
            calls.append(src)
            if threading.current_thread().name.startswith("follower"):
                following.set()  # pre-fix: follower got a second decoder
            else:
                entered.set()
                self.assertTrue(release.wait(5))
                if fail_first:
                    raise OSError("fixture: leader decode failed")
            return real_render(src, size)
        def wait(condition, *args, **kwargs):
            if threading.current_thread().name.startswith("follower"):
                following.set()  # fixed: follower is parked, not decoding
            return real_wait(condition, *args, **kwargs)
        with ThreadPoolExecutor(1, "leader") as leader, ThreadPoolExecutor(1, "follower") as follower:
            with patch.object(thumbs, "render", render), patch.object(threading.Condition, "wait", wait):
                one = leader.submit(thumbs.thumbnail, self.store, first)
                try:
                    self.assertTrue(entered.wait(5))
                    two = follower.submit(thumbs.thumbnail, self.store, second)
                    self.assertTrue(following.wait(5))
                finally:
                    release.set()
                if fail_first:
                    with self.assertRaisesRegex(fixtures.WorkspaceError, "could not be decoded"):
                        one.result(5)
                else:
                    self.assertEqual(one.result(5), two.result(5))
                path, tag = two.result(5)
        self.assertTrue(path.is_file())
        self.assertEqual(thumbs.thumbnail(self.store, first), (path, tag))
        self.assertEqual(list(path.parent.glob("*.part")), [])
        return len(calls)

    def test_two_jobs_same_bytes_one_cold_render(self):
        self.assertEqual(self.run_pair(), 1)

    def test_failed_leader_releases_slot_for_follower(self):
        self.assertEqual(self.run_pair(fail_first=True), 2)

    def test_distinct_sizes_can_use_both_slots(self):
        thumbs = fixtures.asset_thumbs
        asset = self.register(fixtures.encoded(Image.new("RGB", (81, 53), "green")))
        both, real = threading.Barrier(2), thumbs.render
        def rendezvous(src, size):
            both.wait(5)
            return real(src, size)
        with patch.object(thumbs, "render", rendezvous), ThreadPoolExecutor(2) as workers:
            paths = [f.result(8)[0] for f in [workers.submit(thumbs.thumbnail, self.store, asset, w) for w in (256, 384)]]
        self.assertNotEqual(*paths)
        self.assertTrue(all(p.is_file() for p in paths))


class ThumbnailHTTPReads(unittest.TestCase):
    setUp = http.ResponseSecurityTests.setUp
    serve = http.ResponseSecurityTests.serve
    request = http.ResponseSecurityTests.request

    def test_warm_get_and_revalidation_check_scope_once_each(self):
        path = '/api/assets/' + self.asset['id'] + '/thumb'
        status, first, headers = self.request(path)
        self.assertEqual(status, 200)
        tag = dict(headers)['ETag']
        with patch.object(self.studio.assets, "get", wraps=self.studio.assets.get) as reads:
            self.assertEqual(self.request(path)[:2], (200, first))
            self.assertEqual(self.request(path, headers={'If-None-Match': tag})[:2], (304, b''))
        self.assertEqual(reads.call_count, 2)
        self.assertEqual([call.kwargs['privacy'] for call in reads.call_args_list], ['regular', 'regular'])

    def test_private_and_regular_use_separate_cache_roots_and_headers(self):
        # Register the exact same PNG into another scope. Scope is tested even on a hot hit.
        source = self.studio.assets.file(self.asset['id'])
        private_id = self.studio.assets.register(
            {'id': 'private-synthetic', 'privacy': 'private', 'outputs': [{'filename': 'same.png'}]}, 0, source)
        regular = '/api/assets/' + self.asset['id'] + '/thumb'
        private = '/api/assets/' + private_id + '/thumb'
        first = self.request(regular)
        with patch.object(fixtures.asset_thumbs, 'render', wraps=fixtures.asset_thumbs.render) as render:
            for scope in ('private', 'all'):
                status, body, headers = self.request(private + '?privacy=' + scope)
                self.assertEqual((status, body), (200, first[1]))
                self.assertEqual(dict(headers)['Cache-Control'], 'no-store')
                self.assertNotIn('ETag', dict(headers))
            self.assertEqual(render.call_count, 1)
        self.assertNotEqual(self.request(private)[0], 200)
