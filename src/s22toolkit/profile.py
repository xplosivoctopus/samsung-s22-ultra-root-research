"""Conservative comparison with a historical configuration, not attestation."""
import re

PATTERNS = {
    'model': r'SM-[A-Z0-9]{3,12}', 'region': r'[A-Z]{2}', 'csc': r'[A-Z]{3}',
    'firmware': r'[A-Z0-9]{8,24}', 'android': r'[0-9]{1,2}',
    'one_ui': r'[0-9]{1,2}(?:\.[0-9])?',
    'kernel': r'[0-9]{1,2}\.[0-9]{1,3}\.[0-9]{1,3}',
    'flash_locked': r'[01]', 'device_state': r'locked|unlocked',
    'verified_boot': r'green|yellow|orange|red',
    'security_patch': r'[0-9]{4}-[0-9]{2}-[0-9]{2}',
}
HISTORICAL = dict(model='SM-S908U', region='US', csc='CHA', firmware='S908USQU8GYJ1',
                  android='16', one_ui='8', kernel='5.10.236', flash_locked='1', device_state='locked')

def normalize(data):
    if not isinstance(data, dict) or set(data) - PATTERNS.keys():
        raise ValueError('invalid_profile')
    for key, value in data.items():
        if not isinstance(value, str) or not re.fullmatch(PATTERNS[key], value):
            raise ValueError('invalid_profile')
    return dict(sorted(data.items()))

def bootloader_revision(firmware):
    match = re.fullmatch(r'S908USQ[US]([0-9])[A-Z][A-Z0-9]{3}', firmware)
    return int(match[1]) if match else None

def assess(data):
    data = normalize(data)
    differences = sorted(k for k, v in HISTORICAL.items() if data.get(k) != v)
    return {'status': 'unverified' if differences else 'historical_profile_match',
            'observations': data, 'unverified_fields': differences,
            'bootloader_revision': bootloader_revision(data.get('firmware', '')),
            'limitations': ['Configuration observations are not fresh hardware attestation.',
                           'Historical profile: locked bootloader with temporary managed root only.',
                           'No claim of root availability, persistent root, bootloader or carrier unlock.']}
