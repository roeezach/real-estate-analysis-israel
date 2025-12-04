# Pre-flight Check: RealEstateIntel Production Launch

## 1. Required Environment Variables
You must gather these values before running the deployment script.

| Variable Name | Description | Example Value |
|---|---|---|
| `OpenAiApiKey` | API key for OpenAI (GPT-4) | `sk-...` |
| `PostgresAdminPassword` | Secure password for the production Database | `CorrectHorseBatteryStaple123!` |

## 2. Infrastructure Deployment
Navigate to the root directory and run the deployment script.

**PowerShell Command:**
```powershell
.\scripts\deploy-to-azure.ps1 `
    -Environment prod `
    -Location eastus `
    -OpenAiApiKey "sk-your-key-here" `
    -PostgresAdminPassword "your-secure-password"
```

## 3. Frontend Configuration Issue (CRITICAL)
**Status**: ⚠️ **Blocker Identified**
The frontend code currently has hardcoded localhost URLs and does not utilize the environment variables injected by the infrastructure.

**Fix Required**:
1. Update `src/frontend/src/components/PropertySearch.tsx` to use `import.meta.env.VITE_API_BASE_URL`.
2. Update `src/frontend/nginx.conf` or `src/frontend/Dockerfile` to ensure API requests are routed correctly or the environment variable is baked in.
3. Update `scripts/deploy-to-azure.ps1` to pass the backend URL as a build argument to the frontend docker build.

## 4. Service-Specific Checks

### Agent Orchestrator Service
- **Env Vars**: `VALUATION_SERVICE_URL` defaults to localhost. The Bicep file correctly overrides this to the internal container app URL (`https://...`). **Status: OK**.
- **Dependencies**: Requires `openai` and `chromadb`. Ensure OpenAI quota is sufficient.

### Valuation Service
- **Database**: Defaults to SQLite if Postgres is not configured. The Bicep file injects `POSTGRES_CONNECTION_STRING`, so it should auto-detect and use Postgres. **Status: OK**.
- **Messaging**: Uses Event Hubs (Kafka protocol). Bicep sets `KAFKA_BROKER`. **Status: OK**.

### Report Service
- **Endpoints**: Frontend calls `http://localhost:8080/api/report/generate`. This will **FAIL** in production because the browser cannot reach `localhost:8080`.
- **Fix**: Frontend must use the deployed Report Service URL (which needs to be passed as an env var to Frontend).

## 5. Immediate Action Plan (Next 30 Mins)

1. **Fix Frontend Code**:
   - Replace `http://localhost:8080/api/report/generate` with dynamic URL.
   - Replace `/api/agent/analyze` with dynamic URL.
2. **Update Build Script**:
   - Modify `deploy-to-azure.ps1` to capture `agentServiceUrl` and `reportServiceUrl` and pass them as `--build-arg` to the frontend build.
3. **Deploy**:
   - Run the PowerShell script.

## 6. Verification Steps (Post-Deploy)
1. Go to the `Frontend URL` output by the script.
2. Open Browser Developer Tools (Network Tab).
3. Try to analyze a property (e.g., "Tel Aviv").
4. Verify the request goes to `https://<agent-service-url>/agent/analyze` (NOT localhost).
5. Verify the "Download Report" button triggers a request to `https://<report-service-url>/...`.
