param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("k8s-read", "k8s-action", "k8s-admin", "supervisor")]
    [string]$Agent,

    [string]$EnvFile = (Join-Path $PSScriptRoot "..\.env"),
    [string]$Tag,
    [string]$Repository,
    [string]$Platform,
    [string]$Builder = "agentcore-builder"
)

$ErrorActionPreference = "Stop"

function Import-DotEnv {
    param([string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        throw "Env file not found: $Path. Copy runtimes/aws/.env.example to runtimes/aws/.env and fill in required values."
    }

    Get-Content -LiteralPath $Path | ForEach-Object {
        $line = $_.Trim()
        if (-not $line -or $line.StartsWith("#")) {
            return
        }

        $key, $value = $line -split "=", 2
        if (-not $key) {
            return
        }

        $key = $key.Trim()
        $value = if ($null -eq $value) { "" } else { $value.Trim() }
        $value = $value.Trim('"').Trim("'")
        [Environment]::SetEnvironmentVariable($key, $value, "Process")
    }
}

function Require-Env {
    param([string]$Name)

    $value = [Environment]::GetEnvironmentVariable($Name, "Process")
    if ([string]::IsNullOrWhiteSpace($value)) {
        throw "Missing required environment variable: $Name"
    }

    return $value
}

$repoDefaults = @{
    "k8s-read"   = "k8s-read-agent"
    "k8s-action" = "k8s-action-agent"
    "k8s-admin"  = "k8s-admin-agent"
    "supervisor" = "k8s-supervisor-agent"
}

$contextDefaults = @{
    "k8s-read"   = "agents/k8s/read"
    "k8s-action" = "agents/k8s/action"
    "k8s-admin"  = "agents/k8s/admin"
    "supervisor" = "agents/supervisor"
}

$tagEnvNames = @{
    "k8s-read"   = "K8S_READ_IMAGE_TAG"
    "k8s-action" = "K8S_ACTION_IMAGE_TAG"
    "k8s-admin"  = "K8S_ADMIN_IMAGE_TAG"
    "supervisor" = "SUPERVISOR_IMAGE_TAG"
}

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
Import-DotEnv -Path $EnvFile

$accountId = Require-Env "AWS_ACCOUNT_ID"
$region = Require-Env "AWS_REGION"
$repositoryPrefix = [Environment]::GetEnvironmentVariable("ECR_REPOSITORY_PREFIX", "Process")
if ([string]::IsNullOrWhiteSpace($repositoryPrefix)) {
    $repositoryPrefix = "agentcore"
}

if ([string]::IsNullOrWhiteSpace($Repository)) {
    $Repository = "$repositoryPrefix/$($repoDefaults[$Agent])"
}

if ([string]::IsNullOrWhiteSpace($Tag)) {
    $Tag = [Environment]::GetEnvironmentVariable($tagEnvNames[$Agent], "Process")
}

if ([string]::IsNullOrWhiteSpace($Tag)) {
    $Tag = [Environment]::GetEnvironmentVariable("IMAGE_TAG", "Process")
}

if ([string]::IsNullOrWhiteSpace($Tag)) {
    $Tag = "v1"
}

if ([string]::IsNullOrWhiteSpace($Platform)) {
    $Platform = [Environment]::GetEnvironmentVariable("IMAGE_PLATFORM", "Process")
}

if ([string]::IsNullOrWhiteSpace($Platform)) {
    $Platform = "linux/arm64"
}

$registry = "$accountId.dkr.ecr.$region.amazonaws.com"
$imageUri = "$registry/$Repository`:$Tag"
$cacheUri = "$registry/$Repository`:buildcache"
$context = Join-Path $root $contextDefaults[$Agent]

if (-not (Test-Path -LiteralPath $context)) {
    throw "Build context not found: $context"
}

$exists = docker buildx ls | Select-String -SimpleMatch $Builder
if (-not $exists) {
    docker buildx create --name $Builder --driver docker-container --use
} else {
    docker buildx use $Builder
}

docker buildx inspect --bootstrap

aws ecr get-login-password --region $region |
    docker login --username AWS --password-stdin $registry

docker buildx build `
    --platform $Platform `
    -t $imageUri `
    --cache-from type=registry,ref=$cacheUri `
    --cache-to type=registry,ref=$cacheUri,mode=max `
    --push $context

Write-Host "Pushed $imageUri"
