from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_health() -> None:
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json()['status'] == 'healthy'


def test_rigging_endpoint_returns_layered_response() -> None:
    response = client.post(
        '/api/rigging/components',
        json={
            'description': (
                '4-leg chain sling EN 818-4, 10 mm Grade 80, leg length 3 m, '
                'WLL 5.6 t at 45 deg, offshore master link, eye hooks with latch'
            ),
            'strict_mode': True,
            'sling_count': 1,
        },
    )

    assert response.status_code == 200
    body = response.json()

    assert body['engine_version']
    assert body['rule_engine_version']
    assert body['catalog_version']
    assert body['standards_revision']
    assert body['calculation_profile']

    assert 'input_spec' in body
    assert 'derived_values' in body
    assert 'validation_results' in body

    assert body['input_spec']['assembly_family'] == 'chain_sling'
    assert body['input_spec']['legs'] == 4
    assert body['derived_values']['angle_deg'] == 45.0
    assert body['validation_results']['risk_level'] in {'SAFE', 'CAUTION', 'UNSAFE', 'INVALID'}


def test_strict_mode_returns_invalid_for_missing_critical_data() -> None:
    response = client.post(
        '/api/rigging/components',
        json={
            'description': '4-leg chain sling grade 80, hooks with latch',
            'strict_mode': True,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body['validation_results']['risk_level'] == 'INVALID'
    categories = {failure['failure_type'] for failure in body['validation_results']['failures']}
    assert 'INPUT_ERROR' in categories


def test_contradiction_detection_prefers_explicit_total_chain_length() -> None:
    response = client.post(
        '/api/rigging/components',
        json={
            'description': (
                '4-leg chain sling EN818-4, 10 mm Grade 80, leg length 3 m, '
                'total chain length 20 m, WLL 5.6 t at 45 deg'
            ),
            'strict_mode': False,
        },
    )

    assert response.status_code == 200
    body = response.json()
    chain = next(item for item in body['components'] if item['component_type'] == 'chain_leg')
    assert chain['total_required'] == 20.0
    assert any('Declared total chain length differs' in warning for warning in body['validation_results']['warnings'])


def test_angle_policy_flags_below_30_as_unsafe() -> None:
    response = client.post(
        '/api/rigging/components',
        json={
            'description': (
                '4-leg chain sling EN 818-4, 13 mm Grade 80, leg length 4 m, '
                'WLL 11.2 t at 25 deg'
            ),
            'strict_mode': False,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body['validation_results']['risk_level'] in {'UNSAFE', 'INVALID'}


def test_configure_endpoint_keeps_compatibility_fields() -> None:
    response = client.post(
        '/api/configure',
        json={
            'mode': 'free_text',
            'free_text': 'single leg wire rope sling EN13414-1 length 9.15 m diameter 28 mm soft eye 600 mm SWL 10.1 t',
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert 'components' in body
    assert 'swl' in body
    assert 'spec_label' in body
    assert 'component_svg' in body
    assert 'assembly_svg' in body
