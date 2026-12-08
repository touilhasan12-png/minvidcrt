from engine.config import load_config


def test_default_profile_is_fast_eevee():
    cfg = load_config('config.yaml')
    assert cfg['quality']['profile'] == 'eevee_cinematic'
    assert cfg['render']['engine'] == 'BLENDER_EEVEE_NEXT'
    assert cfg['render']['persistent_data'] is True
    assert cfg['quality']['motion_blur'] is False


def test_cycles_optix_profile_overrides_render():
    cfg = load_config('config.yaml', 'cycles_optix')
    assert cfg['render']['engine'] == 'CYCLES'
    assert cfg['render']['device'] == 'OPTIX'
    assert cfg['render']['samples'] <= 48
    assert cfg['render']['denoise'] is True
    assert cfg['render']['max_bounces'] == 3


def test_quality_profile_still_available():
    cfg = load_config('config.yaml', 'cycles_quality')
    assert cfg['render']['samples'] == 96
    assert cfg['quality']['motion_blur'] is True
