# upload-secrets.ps1
# Script simple para subir secretos a GitHub usando la CLI gh (para Docker Swarm)

Write-Host "Iniciando subida de secretos a GitHub..."

# Solicitar datos sensibles por consola para no exponerlos en Git
$GHCR_PATH = Read-Host -Prompt "Ingresa tu GitHub Personal Access Token (GHCR_PATH)"
$VPS_SSH_KEY = Read-Host -Prompt "Ingresa la contraseña/llave de tu VPS (VPS_SSH_KEY)"

if (-not $GHCR_PATH -or -not $VPS_SSH_KEY) {
    Write-Error "El token GHCR_PATH y la clave VPS_SSH_KEY son obligatorios para continuar."
    exit 1
}

# 1. Subir variables del VPS
Write-Host "Subiendo VPS_HOST..."
gh secret set VPS_HOST --body "161.97.140.245"

Write-Host "Subiendo VPS_USER..."
gh secret set VPS_USER --body "1803980844"

Write-Host "Subiendo VPS_SSH_KEY..."
gh secret set VPS_SSH_KEY --body $VPS_SSH_KEY

Write-Host "Subiendo VPS_SSH_PORT..."
gh secret set VPS_SSH_PORT --body "1987"

# 2. Subir Token de GitHub (GHCR)
Write-Host "Subiendo GHCR_PATH..."
gh secret set GHCR_PATH --body $GHCR_PATH

# 3. Subir variables de entorno necesarias para stack_environment.yml
Write-Host "Subiendo variables de entorno de la aplicación..."
gh secret set FLASK_ENV --body "production"
gh secret set SECRET_KEY --body "clave-secreta-dev-ghcr"
gh secret set DB_NAME --body "ghcr"
gh secret set DB_USER --body "postgres"
gh secret set DB_PASSWORD --body "postgres"

Write-Host "¡Proceso de carga de secretos finalizado con éxito!"
