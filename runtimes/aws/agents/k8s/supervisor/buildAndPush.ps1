$ACCOUNT_ID="325137989584"
$REGION="us-east-1"
$REPO="agentcore/k8s-supervisor-agent"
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

aws ecr get-login-password --region us-east-1 |
docker login --username AWS --password-stdin 325137989584.dkr.ecr.us-east-1.amazonaws.com

docker buildx build `
  --platform linux/arm64 `
  -t $IMAGE_URI `
  --cache-from type=registry,ref=$CACHE_URI `
  --cache-to type=registry,ref=$CACHE_URI,mode=max `
  --push .
