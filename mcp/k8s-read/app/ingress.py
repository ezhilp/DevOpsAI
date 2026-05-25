from typing import Any, cast
from kubernetes.client.models.v1_ingress import V1Ingress
from kubernetes.client.exceptions import ApiException
from app.connections import get_k8s_client, NETWORKING_API

# =========================
# INGRESS DETAILS
# =========================
def get_ingress_details(
    ingress_name: str,
    namespace: str,
    cluster_id: str | None = None
) -> dict[str, Any]:

    networking_v1 = get_k8s_client(NETWORKING_API)

    result: dict[str, Any] = {
        "success": False,
        "cluster_id": cluster_id,
        "ingress": None,
        "rules": [],
        "tls": [],
        "load_balancer": {},
    }

    try:
        ingress = cast(
            V1Ingress,
            networking_v1.read_namespaced_ingress(
                name=ingress_name,
                namespace=namespace
            )
        )

        metadata = ingress.metadata
        spec = ingress.spec
        status = ingress.status

        rules = []
        for rule in spec.rules if spec and spec.rules else []:
            paths = []

            if rule.http and rule.http.paths:
                for path in rule.http.paths:
                    backend = path.backend
                    service = backend.service if backend else None
                    port = service.port if service and service.port else None

                    paths.append({
                        "path": path.path,
                        "path_type": path.path_type,
                        "service_name": service.name if service else None,
                        "service_port_name": port.name if port else None,
                        "service_port_number": port.number if port else None,
                    })

            rules.append({
                "host": rule.host,
                "paths": paths,
            })

        tls = []
        for item in spec.tls if spec and spec.tls else []:
            tls.append({
                "hosts": item.hosts if item.hosts else [],
                "secret_name": item.secret_name,
            })

        load_balancer = {
            "ingress": []
        }

        lb_ingress = (
            status.load_balancer.ingress
            if status and status.load_balancer and status.load_balancer.ingress
            else []
        )

        for item in lb_ingress:
            load_balancer["ingress"].append({
                "ip": item.ip,
                "hostname": item.hostname,
            })

        result = {
            "success": True,
            "cluster_id": cluster_id,
            "ingress": {
                "name": metadata.name if metadata else None,
                "namespace": metadata.namespace if metadata else None,
                "uid": metadata.uid if metadata else None,
                "labels": metadata.labels if metadata and metadata.labels else {},
                "annotations": metadata.annotations if metadata and metadata.annotations else {},
                "ingress_class_name": spec.ingress_class_name if spec else None,
                "default_backend": None,
            },
            "rules": rules,
            "tls": tls,
            "load_balancer": load_balancer,
        }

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