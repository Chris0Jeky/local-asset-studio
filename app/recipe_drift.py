"""Bounded, prompt-safe explanations of imported workflow drift."""
import re


def summary(old, new):
    def label(value): return ' '.join(str(value).split())[:40]
    def order(node_id): return tuple((0,int(part)) if part.isdecimal() else (1,part) for part in re.split(r'(\d+)',str(node_id))) + ((1,str(node_id)),)
    def value(field, item):
        if isinstance(item,str):
            # Custom nodes use arbitrary prompt input names; only model filenames are safe to show.
            if field not in ('ckpt_name','checkpoint_name','lora_name','unet_name','vae_name','clip_name','clip_name1','clip_name2','model_name','diffusion_model'): return None
            item=item.replace('\\','/').rsplit('/',1)[-1]
            return label(item) if len(item)<=40 else None
        text=str(item) if item is None or isinstance(item,(bool,int,float)) else None
        return text if text is not None and len(text)<=40 else None
    def link(item): return isinstance(item,list) and len(item)==2 and isinstance(item[0],str) and type(item[1]) is int
    def field_change(name, left, right, field):
        if field not in right: return name+' removed'
        if field not in left: return name+' added'
        if link(left[field]) or link(right[field]): return name+' link changed'
        a=value(field,left[field]);b=value(field,right[field])
        detail=f'{a}→{b}' if a is not None and b is not None else 'text changed' if isinstance(left[field],str) or isinstance(right[field],str) else 'value changed'
        return name+' '+detail

    shown = []
    total = 0
    for node_id in sorted(old.keys() | new.keys(), key=order):
        before = old.get(node_id); after = new.get(node_id)
        before = before if isinstance(before, dict) else {}
        after = after if isinstance(after, dict) else {}
        prefix = 'node ' + label(node_id) if len(shown) < 6 else ''
        if node_id not in old or node_id not in new:
            total += 1
            if len(shown) < 6:
                node, action = (after, 'added') if node_id not in old else (before, 'removed')
                shown.append(f'{prefix} {label(node.get("class_type",""))} {action}'.replace('  ', ' '))
            continue
        if before.get('class_type') != after.get('class_type'):
            total += 1
            if len(shown) < 6:
                shown.append(f'{prefix} class_type {label(before.get("class_type","?"))}→{label(after.get("class_type","?"))}')
        if len(shown) < 6 and after.get('class_type'):
            prefix += ' ' + label(after['class_type'])
        left = before.get('inputs'); right = after.get('inputs')
        left = left if isinstance(left, dict) else {}
        right = right if isinstance(right, dict) else {}
        fields = left.keys() | right.keys()
        # Ordering and formatting matter only for the six display candidates.
        for field in sorted(fields) if len(shown) < 6 else fields:
            if field in left and field in right and left[field] == right[field]:
                continue
            total += 1
            if len(shown) < 6:
                shown.append(field_change(f'{prefix} {label(field)}', left, right, field))
    remaining = total - len(shown)
    while shown:
        result='; '.join(shown+([f'+{remaining} more'] if remaining else []))
        if len(result)<400: return result
        shown.pop()
        remaining += 1
    return ''
