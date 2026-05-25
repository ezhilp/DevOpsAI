from pydantic import BaseModel, Field

class get_pod_request(BaseModel):
    cluster_id: str = Field(..., description="Cluster ID")
    namespace: str = Field(default="default", description="Namespace name")
    pod_name: str = Field(..., description="Pod name")

class get_node_request(BaseModel):
    cluster_id: str = Field(..., description="Cluster ID")
    node_name: str = Field(..., description="Node name")

class get_service_request(BaseModel):
    cluster_id: str = Field(..., description="Cluster ID")
    namespace: str = Field(default="default", description="Namespace name")
    service_name: str = Field(..., description="Service name")

class get_ingress_request(BaseModel):
    cluster_id: str = Field(..., description="Cluster ID")
    namespace: str = Field(default="default", description="Namespace name")
    ingress_name: str = Field(..., description="Ingress name")