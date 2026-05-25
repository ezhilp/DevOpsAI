from pydantic import ValidationError
import pytest

from app.requests import (
    get_ingress_request,
    get_node_request,
    get_pod_request,
    get_service_request,
)


def test_pod_request_defaults_namespace():
    request = get_pod_request(cluster_id="cluster-a", pod_name="api-123")

    assert request.cluster_id == "cluster-a"
    assert request.namespace == "default"
    assert request.pod_name == "api-123"


def test_service_request_accepts_custom_namespace():
    request = get_service_request(
        cluster_id="cluster-a",
        namespace="platform",
        service_name="api",
    )

    assert request.namespace == "platform"
    assert request.service_name == "api"


@pytest.mark.parametrize(
    ("model", "payload"),
    [
        (get_pod_request, {"cluster_id": "c1"}),
        (get_node_request, {"cluster_id": "c1"}),
        (get_service_request, {"cluster_id": "c1"}),
        (get_ingress_request, {"cluster_id": "c1"}),
    ],
)
def test_request_models_require_resource_name(model, payload):
    with pytest.raises(ValidationError):
        model(**payload)
