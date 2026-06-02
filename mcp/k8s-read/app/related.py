from typing import Any

from kubernetes.client.exceptions import ApiException

from app.connections import APPS_API, CORE_API, NETWORKING_API, get_k8s_client


SUPPORTED_RESOURCE_KINDS = {
    "deployment",
    "ingress",
    "pod",
    "persistentvolume",
    "persistentvolumeclaim",
    "pv",
    "pvc",
    "replicaset",
    "service",
    "svc",
}

APP_LABEL_KEYS = (
    "app.kubernetes.io/instance",
    "app.kubernetes.io/name",
    "app.kubernetes.io/component",
    "app.kubernetes.io/part-of",
    "app",
    "release",
)

HELM_ANNOTATION_KEYS = (
    "meta.helm.sh/release-name",
    "meta.helm.sh/release-namespace",
)


def get_related_resources(
    resource_kind: str,
    name: str,
    namespace: str | None = None,
    cluster_id: str | None = None,
) -> dict[str, Any]:
    """
    Find Kubernetes resources related to a known resource by labels, Helm metadata,
    selectors, owners, ingress backends, and PVC/PV claim references.
    """
    normalized_kind = _normalize_kind(resource_kind)
    result: dict[str, Any] = {
        "success": False,
        "cluster_id": cluster_id,
        "namespace": namespace,
        "source": {
            "kind": normalized_kind,
            "name": name,
            "namespace": namespace,
        },
        "matched_by": {
            "labels": {},
            "annotations": {},
            "selectors": [],
            "owner_references": [],
            "service_names": [],
            "pvc_names": [],
        },
        "resources": _empty_resources(),
    }

    if normalized_kind not in SUPPORTED_RESOURCE_KINDS:
        result["error"] = {
            "type": "ValueError",
            "message": (
                f"Unsupported resource_kind '{resource_kind}'. Supported values: "
                f"{sorted(SUPPORTED_RESOURCE_KINDS)}"
            ),
        }
        return result

    try:
        core = get_k8s_client(api_type=CORE_API, cluster_id=cluster_id)
        apps = get_k8s_client(api_type=APPS_API, cluster_id=cluster_id)
        networking = get_k8s_client(api_type=NETWORKING_API, cluster_id=cluster_id)

        source = _read_source(core, apps, networking, normalized_kind, name, namespace)
        if normalized_kind in {"persistentvolume", "pv"} and not namespace:
            namespace = _pv_claim_namespace(source)
            result["namespace"] = namespace
            result["source"]["namespace"] = namespace
        source_metadata = _metadata(source)
        source_spec = getattr(source, "spec", None)

        labels = _labels(source)
        annotations = _annotations(source)
        match_labels = _match_labels(labels, annotations)
        selectors = _source_selectors(normalized_kind, source_spec, labels)
        owner_references = _owner_references(source_metadata)

        result["source"].update({
            "labels": labels,
            "annotations": annotations,
        })
        result["matched_by"]["labels"] = match_labels
        result["matched_by"]["annotations"] = _match_annotations(annotations)
        result["matched_by"]["selectors"] = selectors
        result["matched_by"]["owner_references"] = owner_references

        resources = _empty_resources()
        source_service_names = _ingress_service_names(source) if normalized_kind == "ingress" else set()
        if normalized_kind in {"service", "svc"}:
            source_service_names.add(name)
        source_pvc_names = set()
        if normalized_kind in {"persistentvolumeclaim", "pvc"}:
            source_pvc_names.add(name)
        if normalized_kind in {"persistentvolume", "pv"} and _pv_claim_name(source):
            source_pvc_names.add(_pv_claim_name(source))

        deployments = _safe_items(
            apps.list_namespaced_deployment(namespace=namespace)
        ) if namespace else []
        replica_sets = _safe_items(
            apps.list_namespaced_replica_set(namespace=namespace)
        ) if namespace else []
        pods = _safe_items(
            core.list_namespaced_pod(namespace=namespace)
        ) if namespace else []
        services = _safe_items(
            core.list_namespaced_service(namespace=namespace)
        ) if namespace else []
        ingresses = _safe_items(
            networking.list_namespaced_ingress(namespace=namespace)
        ) if namespace else []
        pvcs = _safe_items(
            core.list_namespaced_persistent_volume_claim(namespace=namespace)
        ) if namespace else []
        pvs = _safe_items(core.list_persistent_volume())

        owner_names = _owner_names(owner_references)

        for service in services:
            if _name(service) in source_service_names:
                resources["services"].append(_service_summary(service))
                selector = dict(getattr(getattr(service, "spec", None), "selector", None) or {})
                if selector:
                    selectors.append(selector)

        for deployment in deployments:
            if _is_related_workload(deployment, match_labels, selectors, owner_names, name):
                resources["deployments"].append(_deployment_summary(deployment))
                selectors.extend(_source_selectors("deployment", getattr(deployment, "spec", None), _labels(deployment)))

        for replica_set in replica_sets:
            if _is_related_workload(replica_set, match_labels, selectors, owner_names, name):
                resources["replica_sets"].append(_replica_set_summary(replica_set))
                selectors.extend(_source_selectors("replicaset", getattr(replica_set, "spec", None), _labels(replica_set)))

        for pod in pods:
            if _is_related_pod(pod, match_labels, selectors, owner_names, source_pvc_names, name):
                resources["pods"].append(_pod_summary(pod))

        pod_names = {item["name"] for item in resources["pods"]}
        for service in services:
            if _is_related_service(service, match_labels, pods, pod_names, name):
                resources["services"].append(_service_summary(service))

        service_names = {item["name"] for item in resources["services"]}
        if normalized_kind in {"service", "svc"}:
            service_names.add(name)
        result["matched_by"]["service_names"] = sorted(service_names)

        for ingress in ingresses:
            if _is_related_ingress(ingress, match_labels, service_names, name):
                resources["ingresses"].append(_ingress_summary(ingress))

        pvc_names = source_pvc_names | _pod_pvc_names([
            pod for pod in pods if _name(pod) in pod_names
        ])
        for pvc in pvcs:
            if (
                _name(pvc) in pvc_names
                or _labels_match(_labels(pvc), match_labels)
                or _name(pvc) == name
            ):
                resources["pvcs"].append(_pvc_summary(pvc))
                if _name(pvc):
                    pvc_names.add(_name(pvc))
        result["matched_by"]["pvc_names"] = sorted(pvc_names)

        for pv in pvs:
            if (
                _labels_match(_labels(pv), match_labels)
                or _pv_claim_name(pv) in pvc_names
                or _name(pv) == name
            ):
                resources["pvs"].append(_pv_summary(pv))

        result["resources"] = _dedupe_resources(resources)
        result["success"] = True

    except ApiException as e:
        result["error"] = {
            "type": type(e).__name__,
            "message": str(e),
        }
    except Exception as e:
        result["error"] = {
            "type": type(e).__name__,
            "message": str(e),
        }

    return result


def _normalize_kind(resource_kind: str) -> str:
    return resource_kind.strip().lower().replace("_", "").replace("-", "")


def _empty_resources() -> dict[str, list[dict[str, Any]]]:
    return {
        "services": [],
        "ingresses": [],
        "deployments": [],
        "pods": [],
        "replica_sets": [],
        "pvcs": [],
        "pvs": [],
    }


def _read_source(core: Any, apps: Any, networking: Any, kind: str, name: str, namespace: str | None) -> Any:
    if kind == "pod":
        return core.read_namespaced_pod(name=name, namespace=namespace)
    if kind in {"service", "svc"}:
        return core.read_namespaced_service(name=name, namespace=namespace)
    if kind == "ingress":
        return networking.read_namespaced_ingress(name=name, namespace=namespace)
    if kind == "deployment":
        return apps.read_namespaced_deployment(name=name, namespace=namespace)
    if kind == "replicaset":
        return apps.read_namespaced_replica_set(name=name, namespace=namespace)
    if kind in {"persistentvolumeclaim", "pvc"}:
        return core.read_namespaced_persistent_volume_claim(name=name, namespace=namespace)
    return core.read_persistent_volume(name=name)


def _metadata(resource: Any) -> Any:
    return getattr(resource, "metadata", None)


def _name(resource: Any) -> str | None:
    metadata = _metadata(resource)
    return getattr(metadata, "name", None) if metadata else None


def _namespace(resource: Any) -> str | None:
    metadata = _metadata(resource)
    return getattr(metadata, "namespace", None) if metadata else None


def _labels(resource: Any) -> dict[str, str]:
    metadata = _metadata(resource)
    return dict(getattr(metadata, "labels", None) or {}) if metadata else {}


def _annotations(resource: Any) -> dict[str, str]:
    metadata = _metadata(resource)
    return dict(getattr(metadata, "annotations", None) or {}) if metadata else {}


def _match_labels(labels: dict[str, str], annotations: dict[str, str]) -> dict[str, str]:
    matched = {key: value for key, value in labels.items() if key in APP_LABEL_KEYS and value}
    release_name = annotations.get("meta.helm.sh/release-name")
    if release_name:
        matched.setdefault("app.kubernetes.io/instance", release_name)
        matched.setdefault("release", release_name)
    return matched


def _match_annotations(annotations: dict[str, str]) -> dict[str, str]:
    return {key: value for key, value in annotations.items() if key in HELM_ANNOTATION_KEYS and value}


def _source_selectors(kind: str, spec: Any, labels: dict[str, str]) -> list[dict[str, str]]:
    selectors: list[dict[str, str]] = []
    if kind in {"service", "svc"}:
        selectors.append(dict(getattr(spec, "selector", None) or {}))
    elif kind in {"deployment", "replicaset"}:
        selector = getattr(spec, "selector", None)
        selectors.append(dict(getattr(selector, "match_labels", None) or {}))
    elif labels:
        selectors.append(_match_labels(labels, {}))
    return [selector for selector in selectors if selector]


def _owner_references(metadata: Any) -> list[dict[str, str | None]]:
    owners = []
    for owner in getattr(metadata, "owner_references", None) or []:
        owners.append({
            "kind": getattr(owner, "kind", None),
            "name": getattr(owner, "name", None),
        })
    return owners


def _owner_names(owner_references: list[dict[str, str | None]]) -> set[str]:
    return {owner["name"] for owner in owner_references if owner.get("name")}


def _safe_items(resource_list: Any) -> list[Any]:
    return list(getattr(resource_list, "items", None) or [])


def _labels_match(labels: dict[str, str], required: dict[str, str]) -> bool:
    return bool(required) and all(labels.get(key) == value for key, value in required.items())


def _matches_any_selector(labels: dict[str, str], selectors: list[dict[str, str]]) -> bool:
    return any(
        bool(selector) and all(labels.get(key) == value for key, value in selector.items())
        for selector in selectors
    )


def _is_related_workload(
    workload: Any,
    match_labels: dict[str, str],
    selectors: list[dict[str, str]],
    owner_names: set[str],
    source_name: str,
) -> bool:
    name = _name(workload)
    labels = _labels(workload)
    spec = getattr(workload, "spec", None)
    selector = getattr(spec, "selector", None)
    selector_labels = dict(getattr(selector, "match_labels", None) or {})
    owners = _owner_names(_owner_references(_metadata(workload)))
    return (
        name == source_name
        or name in owner_names
        or source_name in owners
        or _labels_match(labels, match_labels)
        or _matches_any_selector(labels, selectors)
        or _matches_any_selector(selector_labels, selectors)
        or _labels_match(selector_labels, match_labels)
    )


def _is_related_pod(
    pod: Any,
    match_labels: dict[str, str],
    selectors: list[dict[str, str]],
    owner_names: set[str],
    pvc_names: set[str],
    source_name: str,
) -> bool:
    name = _name(pod)
    labels = _labels(pod)
    owners = _owner_names(_owner_references(_metadata(pod)))
    return (
        name == source_name
        or bool(owners & owner_names)
        or source_name in owners
        or bool(_pod_pvc_names([pod]) & pvc_names)
        or _labels_match(labels, match_labels)
        or _matches_any_selector(labels, selectors)
    )


def _is_related_service(
    service: Any,
    match_labels: dict[str, str],
    pods: list[Any],
    related_pod_names: set[str],
    source_name: str,
) -> bool:
    name = _name(service)
    labels = _labels(service)
    spec = getattr(service, "spec", None)
    selector = dict(getattr(spec, "selector", None) or {})
    return (
        name == source_name
        or _labels_match(labels, match_labels)
        or any(_name(pod) in related_pod_names and _matches_any_selector(_labels(pod), [selector]) for pod in pods)
    )


def _is_related_ingress(
    ingress: Any,
    match_labels: dict[str, str],
    service_names: set[str],
    source_name: str,
) -> bool:
    return (
        _name(ingress) == source_name
        or _labels_match(_labels(ingress), match_labels)
        or bool(_ingress_service_names(ingress) & service_names)
    )


def _ingress_service_names(ingress: Any) -> set[str]:
    names = set()
    spec = getattr(ingress, "spec", None)
    for rule in getattr(spec, "rules", None) or []:
        http = getattr(rule, "http", None)
        for path in getattr(http, "paths", None) or []:
            backend = getattr(path, "backend", None)
            service = getattr(backend, "service", None)
            service_name = getattr(service, "name", None)
            if service_name:
                names.add(service_name)
    return names


def _pod_pvc_names(pods: list[Any]) -> set[str]:
    names = set()
    for pod in pods:
        spec = getattr(pod, "spec", None)
        for volume in getattr(spec, "volumes", None) or []:
            claim = getattr(volume, "persistent_volume_claim", None)
            claim_name = getattr(claim, "claim_name", None)
            if claim_name:
                names.add(claim_name)
    return names


def _pv_claim_name(pv: Any) -> str | None:
    spec = getattr(pv, "spec", None)
    claim_ref = getattr(spec, "claim_ref", None)
    return getattr(claim_ref, "name", None) if claim_ref else None


def _pv_claim_namespace(pv: Any) -> str | None:
    spec = getattr(pv, "spec", None)
    claim_ref = getattr(spec, "claim_ref", None)
    return getattr(claim_ref, "namespace", None) if claim_ref else None


def _deployment_summary(deployment: Any) -> dict[str, Any]:
    spec = getattr(deployment, "spec", None)
    status = getattr(deployment, "status", None)
    selector = getattr(spec, "selector", None)
    return {
        "name": _name(deployment),
        "namespace": _namespace(deployment),
        "labels": _labels(deployment),
        "selector": dict(getattr(selector, "match_labels", None) or {}),
        "replicas": getattr(spec, "replicas", None),
        "ready_replicas": getattr(status, "ready_replicas", None),
    }


def _replica_set_summary(replica_set: Any) -> dict[str, Any]:
    spec = getattr(replica_set, "spec", None)
    status = getattr(replica_set, "status", None)
    selector = getattr(spec, "selector", None)
    return {
        "name": _name(replica_set),
        "namespace": _namespace(replica_set),
        "labels": _labels(replica_set),
        "owner_references": _owner_references(_metadata(replica_set)),
        "selector": dict(getattr(selector, "match_labels", None) or {}),
        "replicas": getattr(spec, "replicas", None),
        "ready_replicas": getattr(status, "ready_replicas", None),
    }


def _pod_summary(pod: Any) -> dict[str, Any]:
    spec = getattr(pod, "spec", None)
    status = getattr(pod, "status", None)
    return {
        "name": _name(pod),
        "namespace": _namespace(pod),
        "labels": _labels(pod),
        "owner_references": _owner_references(_metadata(pod)),
        "node": getattr(spec, "node_name", None),
        "phase": getattr(status, "phase", None),
        "pod_ip": getattr(status, "pod_ip", None),
        "pvc_names": sorted(_pod_pvc_names([pod])),
    }


def _service_summary(service: Any) -> dict[str, Any]:
    spec = getattr(service, "spec", None)
    return {
        "name": _name(service),
        "namespace": _namespace(service),
        "labels": _labels(service),
        "type": getattr(spec, "type", None),
        "cluster_ip": getattr(spec, "cluster_ip", None),
        "selector": dict(getattr(spec, "selector", None) or {}),
    }


def _ingress_summary(ingress: Any) -> dict[str, Any]:
    return {
        "name": _name(ingress),
        "namespace": _namespace(ingress),
        "labels": _labels(ingress),
        "service_names": sorted(_ingress_service_names(ingress)),
    }


def _pvc_summary(pvc: Any) -> dict[str, Any]:
    spec = getattr(pvc, "spec", None)
    status = getattr(pvc, "status", None)
    return {
        "name": _name(pvc),
        "namespace": _namespace(pvc),
        "labels": _labels(pvc),
        "storage_class_name": getattr(spec, "storage_class_name", None),
        "volume_name": getattr(spec, "volume_name", None),
        "phase": getattr(status, "phase", None),
    }


def _pv_summary(pv: Any) -> dict[str, Any]:
    spec = getattr(pv, "spec", None)
    status = getattr(pv, "status", None)
    claim_ref = getattr(spec, "claim_ref", None)
    return {
        "name": _name(pv),
        "labels": _labels(pv),
        "storage_class_name": getattr(spec, "storage_class_name", None),
        "claim": {
            "namespace": getattr(claim_ref, "namespace", None) if claim_ref else None,
            "name": getattr(claim_ref, "name", None) if claim_ref else None,
        },
        "phase": getattr(status, "phase", None),
    }


def _dedupe_resources(resources: dict[str, list[dict[str, Any]]]) -> dict[str, list[dict[str, Any]]]:
    deduped: dict[str, list[dict[str, Any]]] = {}
    for resource_type, items in resources.items():
        seen = set()
        deduped[resource_type] = []
        for item in items:
            key = (item.get("namespace"), item.get("name"))
            if key in seen:
                continue
            seen.add(key)
            deduped[resource_type].append(item)
    return deduped
