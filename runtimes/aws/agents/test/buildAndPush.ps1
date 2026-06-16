$ACCOUNT_ID="325137989584"
$REGION="us-east-1"
$REPO="agentcore/general-devops-agent"
$TAG="v2"
$IMAGE_URI="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$REPO`:$TAG"

aws ecr get-login-password --region $REGION |
docker login --username AWS --password-stdin "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com"

docker buildx create --use

docker buildx build `
  --platform linux/arm64 `
  -t $IMAGE_URI `
  --push .