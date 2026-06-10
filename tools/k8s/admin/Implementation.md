# Functionality
admin_delete_resource
admin_patch_resource

## admin_delete_resource
* Input
    - resource type
        - Possible values
            -   pod
                deployment
                replicaset
                service
                ingress
                persistentvolume
                persistentvolumeclaim
                statefulset
                daemonset
                job
                cronjob
                configmap
                secret
                serviceaccount
                role
                rolebinding
                horizontalpodautoscaler
    - name space
        -  not mandatory. Validte internally based on resource type
    - cluster id
* Action
    - Delete resource
* Create methods to delete each resource by name and based on resource type call them internally
* Create enum for actions and expose it with short names like rs, svc, sts, hpa

## admin_patch_resource
* Input
    - resource type
        - Possible values
            -   pod
                deployment
                replicaset
                service
                ingress
                persistentvolume
                persistentvolumeclaim
                statefulset
                daemonset
                job
                cronjob
                configmap
                secret
                serviceaccount
                role
                rolebinding
                horizontalpodautoscaler
    - name space
    - cluster id
    - patch JSON
* Action
    - patch resource
* Create methods to patch each resource by name and based on resource type call them internally
* Create enum for actions and expose it with short names like rs, svc, sts, hpa
