"""User-defined radio profiles, kept locally so catalog refreshes and updates never change them.

Custom profiles use the same validation, CAP band limits and conservative TX power
defaults as community presets. IDs live in their own CUSTOM_ namespace, so an
upstream preset can never replace or collide with one.
"""
from decimal import Decimal,InvalidOperation
import json
import re
import secrets
from .preset_catalog import validate_entry,default_power,supported,experimental,accepted,acknowledgement,PROFILE_PREFIX,ACK_PREFIX

PREFIX='custom_profile_'
ID_PREFIX='CUSTOM_'
LIMIT=16
TITLE_BYTES=32
BANDWIDTHS=(62500,125000,250000,500000,31250,15625)
OVERRIDES=('coding_rate_','path_bytes_')


def is_custom(key):return isinstance(key,str) and key.startswith(ID_PREFIX)


def parse_frequency(value):
    """MHz text or number to integer Hz; at most 1 Hz resolution."""
    try:mhz=Decimal(str(value).strip())
    except InvalidOperation:raise ValueError('Enter the frequency in MHz, for example 909.875') from None
    if not mhz.is_finite():raise ValueError('Enter the frequency in MHz, for example 909.875')
    hz=mhz*1000000
    if hz!=hz.to_integral_value():raise ValueError('Use at most 6 decimal places in MHz')
    return int(hz)


def effective(store,entry):
    """Coding rate and path size shown for a profile, including saved per-profile overrides."""
    def saved(prefix,default,choices):
        try:value=int(store.get(prefix+entry['id'],default))
        except (TypeError,ValueError):return default
        return value if value in choices else default
    return (saved('coding_rate_',entry['radio']['coding_rate'],(5,6,7,8)),
            saved('path_bytes_',entry['path_bytes'],(1,2,3)))


def validate_custom(entry):
    validate_entry(entry)
    if not re.fullmatch(ID_PREFIX+'[0-9A-F]{8}',entry['id']):raise ValueError('Invalid custom profile ID')
    title=entry['title']
    if title!=title.strip() or len(title.encode())>TITLE_BYTES:raise ValueError('Use a name of 1–32 UTF-8 bytes')
    if not supported(entry) and not experimental(entry):
        raise ValueError('Use 868–923 MHz, or up to 928 MHz experimentally')
    return entry


def build(title,frequency,bandwidth,spreading_factor,coding_rate,path_bytes,key=None):
    if not isinstance(title,str) or not title.strip() or len(title.strip().encode())>TITLE_BYTES or not title.isprintable():
        raise ValueError('Use a name of 1–32 UTF-8 bytes')
    values=(bandwidth,spreading_factor,coding_rate,path_bytes)
    if any(type(v) is not int for v in values):raise ValueError('Invalid radio parameters')
    if bandwidth not in BANDWIDTHS:raise ValueError('Unsupported bandwidth')
    frequency=parse_frequency(frequency)
    key=key or ID_PREFIX+secrets.token_hex(4).upper()
    return validate_custom(dict(id=key,title=title.strip(),
        radio=dict(frequency=frequency,bandwidth=bandwidth,spreading_factor=spreading_factor,
                   coding_rate=coding_rate,tx_power=default_power(key,frequency)),path_bytes=path_bytes))


def rows(store=None,settings=None):
    """Valid saved custom profiles sorted by name; corrupt rows never block startup."""
    items=settings.items() if settings is not None else store.db.execute('SELECT key,value FROM settings') if store else ()
    result={}
    for key,value in items:
        if not key.startswith(PREFIX):continue
        try:
            row=validate_custom(json.loads(value))
            if key!=PREFIX+row['id']:raise ValueError('Invalid custom profile')
            result[row['id']]=row
        except (ValueError,TypeError,KeyError):continue
    return dict(sorted(result.items(),key=lambda item:item[1]['title'].casefold()))


def save(store,entry,*,allow_experimental=False):
    """Create or replace a custom profile. Editing the active one updates its snapshot."""
    validate_custom(entry)
    existing=rows(store)
    if entry['id'] not in existing and len(existing)>=LIMIT:raise ValueError(f'Up to {LIMIT} custom profiles')
    if any(k!=entry['id'] and r['title'].casefold()==entry['title'].casefold() for k,r in existing.items()):
        raise ValueError('A custom profile already uses that name')
    active=store.get('region','US')==entry['id']
    needs_ack=experimental(entry) and not accepted(store,entry)
    if active and needs_ack and not allow_experimental:raise ValueError('Experimental frequency requires confirmation')
    encoded=json.dumps(entry,separators=(',',':'))
    with store.db:
        store.db.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',(PREFIX+entry['id'],encoded))
        # The profile's own coding rate and path size are authoritative after an edit.
        for prefix in OVERRIDES:store.db.execute('DELETE FROM settings WHERE key=?',(prefix+entry['id'],))
        if active:
            if needs_ack:store.db.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',(ACK_PREFIX+entry['id'],acknowledgement(entry)))
            store.db.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',(PROFILE_PREFIX+entry['id'],encoded))
        else:store.db.execute('DELETE FROM settings WHERE key=?',(PROFILE_PREFIX+entry['id'],))
    return entry


def delete(store,key):
    if not is_custom(key) or key not in rows(store):raise ValueError('Custom profile not found')
    if store.get('region','US')==key:raise ValueError('Select another region before deleting this profile')
    with store.db:
        for prefix in (PREFIX,PROFILE_PREFIX,ACK_PREFIX,'scope_',*OVERRIDES):
            store.db.execute('DELETE FROM settings WHERE key=?',(prefix+key,))
