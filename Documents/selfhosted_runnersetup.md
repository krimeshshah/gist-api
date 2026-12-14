# GitHub Actions Self-Hosted Runner and Minikube Authentication Setup

## 1. Overview
This setup uses a Docker-based GitHub Actions self-hosted runner running inside WSL2. The runner connects to a local Minikube Kubernetes cluster through Docker networking.

GitHub Actions uses a dedicated Kubernetes ServiceAccount to authenticate with Minikube. Its permissions are restricted through Kubernetes RBAC.

**Architecture**

GitHub Actions → Self-hosted Docker Runner → kubectl → Minikube API Server → Kubernetes RBAC

## 2. Self-Hosted Runner Setup

### 2.1 Prerequisites

The following components are installed and configured:

- Windows 11 with WSL2 and Ubuntu.
- Docker Desktop with WSL integration enabled.
- Minikube using the Docker driver.
- GitHub Actions runner binaries.
- kubectl and Helm in the runner image.
- Docker CLI and Buildx in the runner image.

### 2.2 Build the runner image

The runner Dockerfile uses a multi-stage build to download and configure the GitHub Actions runner and install the required tools.

From the runner project directory:

```bash
docker compose build
```

Validate the image:

```bash
docker images
```

### 2.3 Configure the runner

Generate a temporary registration token from:

GitHub Repository → Settings → Actions → Runners → New self-hosted runner.

Configure the `.env` file:

```dotenv
GITHUB_URL=https://github.com/OWNER/REPOSITORY
RUNNER_TOKEN=<REGISTRATION_TOKEN>
RUNNER_NAME=wsl-docker-runner
```

The registration token is temporary. Do not commit it to Git.

Start the runner:

```bash
docker compose up -d
```

Check runner logs:

```bash
docker compose logs -f runner
```

Expected output includes:

```text
Connected to GitHub
Runner successfully added
Listening for Jobs
```

Validate from GitHub:

Repository → Settings → Actions → Runners

The runner should appear online and idle.

### 2.4 Runner networking and Docker access

The runner joins the existing Docker network named `minikube`.

This allows it to reach the Minikube API server using the Minikube container IP and port:

```text
https://192.168.49.2:8443
```

The Docker socket is mounted into the runner container:

```text
/var/run/docker.sock
```

This allows the runner to execute Docker commands using the Docker Desktop engine.

Validate Docker access:

```bash
docker compose run --rm --no-deps \
  --entrypoint /bin/bash runner \
  -c 'docker version'
```

The command should display both Docker client and server information.

## 3. Kubernetes ServiceAccount Authentication

### 3.1 Create a dedicated namespace

The application and its deployment permissions are isolated in:

```text
gist-api
```

The namespace was created using:

```bash
kubectl create namespace gist-api
```

### 3.2 Create the ServiceAccount

ServiceAccount:

```text
github-runner-deployer
```

Namespace:

```text
gist-api
```

The ServiceAccount has `automountServiceAccountToken: false`. We explicitly provide a short-lived token through our dedicated kubeconfig instead of automatically mounting a token into every pod using this ServiceAccount.

### 3.3 Configure RBAC

A namespace-scoped Role and RoleBinding were created.

The Role permits:

| Resource | Permissions |
|---|---|
| Deployments | get, list, watch, create, update, patch |
| Services | get, list, watch, create, update, patch |
| Pods | get, list, watch |
| ReplicaSets | get, list, watch |
| Events | get, list, watch |

The RoleBinding associates the Role with `github-runner-deployer`.

The ServiceAccount does not have permission to read Secrets, create namespaces, or administer the cluster.

### 3.4 Generate a short-lived token

Generate a token from WSL:

```bash
kubectl create token github-runner-deployer \
  -n gist-api \
  --duration=1h
```

The token is stored in:

```text
runtime/kube/token
```

A host-side refresh script is intended to renew the token periodically. The runner accesses the token through a read-only bind mount.

### 3.5 Configure the dedicated kubeconfig

Two kubeconfig files are maintained:

- `config-wsl`: Uses the WSL host endpoint.
- `config`: Uses the Minikube container endpoint accessible from the runner.

Runner endpoint:

```text
https://192.168.49.2:8443
```

The runner's Compose configuration mounts:

```yaml
volumes:
  - ./runtime/kube:/var/run/kube:ro
```

And sets:

```yaml
environment:
  KUBECONFIG: /var/run/kube/config
```

The kubeconfig references the mounted CA certificate and token file. This avoids embedding the token directly in the kubeconfig.

### 3.6 Configure file permissions

A dedicated Linux group named `kubeaccess` (GID 1002) provides read access to the Kubernetes credentials.

The runner user is a member of this group.

The intended permissions are:

```text
runtime/          750
runtime/kube/     750
config            640
ca.crt             640
token              640
```

The files are group-owned by `kubeaccess`.

The Docker runner image also includes this supplementary group.

## 4. Validate Kubernetes Authentication

Run the following command from the runner project directory:

```bash
docker compose run --rm --no-deps \
  --entrypoint /bin/bash runner \
  -c 'id && kubectl auth whoami'
```

Expected authenticated identity:

```text
system:serviceaccount:gist-api:github-runner-deployer
```

Validate RBAC permissions from WSL:

```bash
kubectl auth can-i create deployments \
  -n gist-api \
  --as=system:serviceaccount:gist-api:github-runner-deployer

kubectl auth can-i patch deployments \
  -n gist-api \
  --as=system:serviceaccount:gist-api:github-runner-deployer

kubectl auth can-i get pods \
  -n gist-api \
  --as=system:serviceaccount:gist-api:github-runner-deployer

kubectl auth can-i get secrets \
  -n gist-api \
  --as=system:serviceaccount:gist-api:github-runner-deployer
```

Expected results:

```text
yes
yes
yes
no
```

This confirms that the ServiceAccount has the required deployment permissions without unnecessary access.

## 5. GitHub Actions Integration

The GitHub Actions workflow uses the runner label:

```yaml
runs-on: [self-hosted, linux, x64, gists-ci]
```

The runner already has:

- kubectl
- Helm
- Docker CLI
- Access to the Minikube Docker network
- The dedicated Kubernetes kubeconfig mounted at `/var/run/kube/config`

Therefore, the deployment job can execute `kubectl` commands directly. We do not need to copy credentials into GitHub repository secrets.

## 6. Security Considerations

- Never commit runner registration tokens or Kubernetes tokens.
- Keep the Kubernetes token short-lived and refresh it periodically.
- Mount Kubernetes credentials read-only into the runner.
- Restrict ServiceAccount permissions using namespace-scoped RBAC.
- Do not use the default ServiceAccount or cluster-admin credentials for CI/CD.
- Protect the runner host and Docker socket because Docker socket access provides substantial control over the Docker host.

**Result:** GitHub Actions can execute Kubernetes deployment commands through the self-hosted runner, authenticated as the dedicated `github-runner-deployer` ServiceAccount.



docker compose config --quiet
docker compose config --services

# Validate mounted resources before registration
docker compose run --rm --no-deps \
  --entrypoint /bin/bash runner \
  -c 'id && \
      ls -l /var/run/docker.sock && \
      ls -l /var/run/kube && \
      kubectl auth whoami'

# verify Docker CLI Access
docker compose run --rm --no-deps \
  --entrypoint /bin/bash runner \
  -c 'id && docker version'

# Docker compose build
 
DOCKER_BUILDKIT=1 docker compose build --progress=plain

docker compose up -d --force-recreate
docker compose ps
docker compose ps -a
docker compose logs -f
docker compose logs --tail=100 runner 

## if change in .env 
docker compose up -d --force-recreate