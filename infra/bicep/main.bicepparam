// Parameters for the dev deployment (Phase 9.1, extended in 9.2).
//
// Only names and non-secret values are committed. Every secret and every
// machine-specific value is read from the environment at deploy time with
// readEnvironmentVariable(), so it never appears on a command line, in shell
// history or in this file. scripts/azure-deploy.sh sets them.
using './main.bicep'

param namePrefix = 'claimsai'
param environmentName = 'dev'
param location = 'northeurope'

param postgresVersion = '17'
param postgresSkuName = 'Standard_B1ms'
param postgresTier = 'Burstable'
param postgresStorageGiB = 32
param postgresAdminLogin = 'claimsadmin'
param postgresDatabaseName = 'agentic_claims'

param containerCpu = '1.0'
param containerMemory = '2Gi'
param minReplicas = 0
param maxReplicas = 1
// The Static Web App origin is appended by main.bicep from the live resource.
param corsAllowedOrigins = ['https://agentic-claims-poc.vercel.app']

// Phase 9.2: the only repository whose main-branch workflows can deploy, and
// the Static Web App region. The service is not offered in North Europe, and
// West Europe refused the resource on 26 October 2026 ("region is currently
// not accepting new customers"), so this is the nearest region that accepted
// it. It holds the static bundle and deployment metadata only — no claim data.
param githubRepository = 'dcopps/agentic-claims-poc'
param staticWebAppLocation = 'eastus2'

// Phase 9.2.1: the deployed Adjuster samples at temperature 0 so the three
// scripted demo scenarios give the Guardrail near-identical reasoning text from
// run to run (the committed default in backend/settings.py stays 0.2 for local
// work). Render carries the same value as a dashboard environment variable.
param adjusterTemperature = '0'

// Prompt 34: the cap on model calls. 5 model-calling actions per caller in 10
// minutes, no caller more than 12 in a day, 30 a day across everyone: at the
// measured cost of a run (under $0.018) 30 a day for a month stays under the
// $20 monthly limit set at the model provider. Render runs on the same
// defaults from backend/settings.py.
param rateLimitEnabled = 'true'
param rateLimitPerCallerLimit = '5'
param rateLimitPerCallerPeriodSeconds = '600'
param rateLimitPerCallerDailyLimit = '12'
param rateLimitDailyCeiling = '30'
// 1: measured on 11 December 2026 from the limiter's log line. The Container
// Apps ingress appends one entry to X-Forwarded-For (an ordinary request
// carried 1 entry, a request with one made-up entry carried 2). A value one
// too high would let a caller forge the address the per-caller limits are
// counted against, so re-measure before changing it.
param rateLimitTrustedProxyHops = '1'

// Secrets and machine-specific values — from the environment only.
param postgresAdminPassword = readEnvironmentVariable('POSTGRES_ADMIN_PASSWORD')
param anthropicApiKey = readEnvironmentVariable('ANTHROPIC_API_KEY')
param mistralApiKey = readEnvironmentVariable('MISTRAL_API_KEY')
// Phase 10: the MCP endpoint's shared token. scripts/azure-deploy.sh reuses the
// value already in Key Vault (or generates one on first deploy), as it does for
// the Postgres password, so a redeploy never rotates it under a connected client.
param mcpSharedToken = readEnvironmentVariable('MCP_SHARED_TOKEN', '')
param deployerClientIp = readEnvironmentVariable('DEPLOYER_CLIENT_IP')
param deployerPrincipalId = readEnvironmentVariable('DEPLOYER_PRINCIPAL_ID')
// Empty on pass 1 (environment only); the image reference on pass 2.
param containerImage = readEnvironmentVariable('CONTAINER_IMAGE', '')
