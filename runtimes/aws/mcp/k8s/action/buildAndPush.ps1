$ACCOUNT_ID="325137989584"
$REGION="us-east-1"
$REPO="agentcore/k8s-action-mcp"
$TAG="v1"

$IMAGE_URI="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$REPO`:$TAG"
$CACHE_URI="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$REPO`:buildcache"

$builder = "agentcore-builder"

$exists = docker buildx ls | Select-String $builder

if (-not $exists) {
    docker buildx create `
        --name $builder `
        --driver docker-container `
        --use
} else {
    docker buildx use $builder
}

docker buildx inspect --bootstrap

docker buildx build `
  --platform linux/arm64 `
  -t $IMAGE_URI `
  --cache-from type=registry,ref=$CACHE_URI `
  --cache-to type=registry,ref=$CACHE_URI,mode=max `
  --push .
