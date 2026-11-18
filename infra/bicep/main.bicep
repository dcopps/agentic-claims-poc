// Azure deployment of the agentic-claims prototype (Phase 9.1, extended in 9.2).
//
// Resource-group scope. Wires nine single-purpose modules in dependency order:
// identities → monitoring → application insights → postgres → registry →
// key vault → static web app → container apps. Secrets arrive as @secure()
// parameters supplied from the shell (see main.bicepparam) and land only in
// Key Vault. Bicep is the only way anything in the resource group is created,
// so `what-if` is a truthful preview and the deployment is reproducible.
//
// The backend's CORS list is composed here from the committed origins plus the
// Static Web App's server-generated hostname, so the frontend origin is never
// a value anyone has to copy from the portal into a file.

targetScope = 'resourceGroup'

// Length limits are set so the Key Vault name (3 + prefix + 1 + env + 1 + 5)
// provably fits its 24-character maximum for every allowed input.
@description('Short prefix for every resource name.')
@minLength(3)
@maxLength(8)
param namePrefix string = 'claimsai'

@description('Environment suffix, e.g. dev.')
@minLength(2)
@maxLength(4)
param environmentName string = 'dev'

@description('Azure region. Defaults to the resource group location.')
param location string = resourceGroup().location

@description('PostgreSQL major version.')
param postgresVersion string = '17'

@description('Postgres compute SKU.')
param postgresSkuName string = 'Standard_B1ms'

@description('Postgres compute tier.')
param postgresTier string = 'Burstable'

@description('Postgres storage in GiB.')
param postgresStorageGiB int = 32

@description('Postgres administrator login.')
param postgresAdminLogin string = 'claimsadmin'

@description('Application database name.')
param postgresDatabaseName string = 'agentic_claims'

@secure()
@description('Postgres administrator password; generated at deploy time.')
param postgresAdminPassword string

@secure()
@description('Anthropic API key.')
param anthropicApiKey string

@secure()
@description('Mistral API key (used by the v1_mistral replay variant).')
param mistralApiKey string

@secure()
@description('Shared bearer token for the MCP endpoint (Phase 10). Empty leaves /mcp unmounted.')
param mcpSharedToken string = ''

@description('Public IPv4 of the deploying machine, for the Postgres firewall.')
param deployerClientIp string

@description('Entra object id of the deploying user, for Key Vault data-plane access.')
param deployerPrincipalId string

@description('Backend image reference. Empty on pass 1 (no Container App yet).')
param containerImage string = ''

@description('Container vCPU.')
param containerCpu string = '1.0'

@description('Container memory.')
param containerMemory string = '2Gi'

@description('Minimum replicas: 0 scales to zero between demos; 1 keeps one warm.')
@minValue(0)
param minReplicas int = 0

@description('Maximum replicas.')
@minValue(1)
param maxReplicas int = 1

@description('Allowed CORS origins besides the Static Web App, which is appended automatically.')
param corsAllowedOrigins array = ['https://agentic-claims-poc.vercel.app']

@description('GitHub repository (owner/name) whose main-branch workflows may deploy.')
param githubRepository string

@description('Region for the Static Web App; the service is not offered in every region.')
param staticWebAppLocation string = 'eastus2'

@description('Adjuster sampling temperature for the deployed backend (LLM__ADJUSTER_TEMPERATURE).')
param adjusterTemperature string = '0'

// The cap on model calls (Prompt 34). Each is the string form of a
// `rate_limit` setting in backend/settings.py; the defaults here are that
// file's defaults, so a deployment with no parameter file is limited the same.
@description('Whether the usage limits are enforced (RATE_LIMIT__ENABLED).')
@allowed(['true', 'false'])
param rateLimitEnabled string = 'true'

@description('Model-calling actions one caller may start in a period (RATE_LIMIT__PER_CALLER_LIMIT).')
param rateLimitPerCallerLimit string = '5'

@description('The per-caller period in seconds (RATE_LIMIT__PER_CALLER_PERIOD_S).')
param rateLimitPerCallerPeriodSeconds string = '600'

@description('Model-calling actions one caller may start in a UTC day (RATE_LIMIT__PER_CALLER_DAILY_LIMIT).')
param rateLimitPerCallerDailyLimit string = '12'

@description('Model-calling actions all callers may start in a UTC day (RATE_LIMIT__DAILY_CEILING).')
param rateLimitDailyCeiling string = '30'

@description('Proxies in front of the backend; 0 trusts no forwarding header (RATE_LIMIT__TRUSTED_PROXY_HOPS). Measure before raising.')
param rateLimitTrustedProxyHops string = '0'

// Deterministic per resource group, so redeploys produce the same names.
var suffix = take(uniqueString(resourceGroup().id), 5)
var base = '${namePrefix}-${environmentName}'

var names = {
  identity: 'id-${base}-backend'
  deployer: 'id-${base}-deployer'
  appInsights: 'appi-${base}'
  staticWebApp: 'swa-${base}'
  logAnalytics: 'log-${base}'
  keyVault: 'kv-${base}-${suffix}'
  // Registry names allow alphanumerics only.
  registry: 'acr${namePrefix}${environmentName}${suffix}'
  postgres: 'psql-${base}-${suffix}'
  environment: 'cae-${base}'
  app: 'ca-${base}-backend'
}

module identity 'modules/identity.bicep' = {
  name: 'identity'
  params: {
    name: names.identity
    location: location
  }
}

module deployerIdentity 'modules/deployer-identity.bicep' = {
  name: 'deployerIdentity'
  params: {
    name: names.deployer
    location: location
    githubRepository: githubRepository
  }
}

module monitoring 'modules/monitoring.bicep' = {
  name: 'monitoring'
  params: {
    name: names.logAnalytics
    location: location
  }
}

module appInsights 'modules/appinsights.bicep' = {
  name: 'appInsights'
  params: {
    name: names.appInsights
    location: location
    workspaceId: monitoring.outputs.id
  }
}

module staticWebApp 'modules/staticwebapp.bicep' = {
  name: 'staticWebApp'
  params: {
    name: names.staticWebApp
    location: staticWebAppLocation
  }
}

// Compact JSON, exactly the form pydantic-settings decodes from the env var.
var corsOrigins = string(concat(corsAllowedOrigins, ['https://${staticWebApp.outputs.defaultHostname}']))

module postgres 'modules/postgres.bicep' = {
  name: 'postgres'
  params: {
    name: names.postgres
    location: location
    version: postgresVersion
    skuName: postgresSkuName
    tier: postgresTier
    storageGiB: postgresStorageGiB
    adminLogin: postgresAdminLogin
    adminPassword: postgresAdminPassword
    databaseName: postgresDatabaseName
    deployerClientIp: deployerClientIp
  }
}

module registry 'modules/acr.bicep' = {
  name: 'registry'
  params: {
    name: names.registry
    location: location
    pullPrincipalId: identity.outputs.principalId
    pushPrincipalId: deployerIdentity.outputs.principalId
  }
}

module keyVault 'modules/keyvault.bicep' = {
  name: 'keyVault'
  params: {
    name: names.keyVault
    location: location
    appPrincipalId: identity.outputs.principalId
    deployerPrincipalId: deployerPrincipalId
    postgresFqdn: postgres.outputs.fqdn
    postgresDatabaseName: postgres.outputs.databaseName
    postgresAdminLogin: postgresAdminLogin
    postgresAdminPassword: postgresAdminPassword
    anthropicApiKey: anthropicApiKey
    mistralApiKey: mistralApiKey
    mcpSharedToken: mcpSharedToken
  }
}

module containerApps 'modules/containerapps.bicep' = {
  name: 'containerApps'
  params: {
    environmentName: names.environment
    appName: names.app
    location: location
    logAnalyticsName: monitoring.outputs.name
    identityId: identity.outputs.id
    acrLoginServer: registry.outputs.loginServer
    containerImage: containerImage
    databaseUrlSecretUri: keyVault.outputs.databaseUrlSecretUri
    anthropicApiKeySecretUri: keyVault.outputs.anthropicApiKeySecretUri
    mistralApiKeySecretUri: keyVault.outputs.mistralApiKeySecretUri
    mcpSharedTokenSecretUri: keyVault.outputs.mcpSharedTokenSecretUri
    corsAllowedOrigins: corsOrigins
    appInsightsConnectionString: appInsights.outputs.connectionString
    adjusterTemperature: adjusterTemperature
    rateLimitEnabled: rateLimitEnabled
    rateLimitPerCallerLimit: rateLimitPerCallerLimit
    rateLimitPerCallerPeriodSeconds: rateLimitPerCallerPeriodSeconds
    rateLimitPerCallerDailyLimit: rateLimitPerCallerDailyLimit
    rateLimitDailyCeiling: rateLimitDailyCeiling
    rateLimitTrustedProxyHops: rateLimitTrustedProxyHops
    deployerPrincipalId: deployerIdentity.outputs.principalId
    cpu: containerCpu
    memory: containerMemory
    minReplicas: minReplicas
    maxReplicas: maxReplicas
  }
}

output registryName string = registry.outputs.name
output registryLoginServer string = registry.outputs.loginServer
output keyVaultName string = keyVault.outputs.name
output postgresServerName string = postgres.outputs.name
output postgresFqdn string = postgres.outputs.fqdn
output containerAppName string = containerApps.outputs.appName
output containerAppFqdn string = containerApps.outputs.appFqdn
output identityPrincipalId string = identity.outputs.principalId
output deployerClientId string = deployerIdentity.outputs.clientId
output deployerPrincipalId string = deployerIdentity.outputs.principalId
output appInsightsName string = appInsights.outputs.name
output staticWebAppName string = staticWebApp.outputs.name
output staticWebAppDefaultHostname string = staticWebApp.outputs.defaultHostname
