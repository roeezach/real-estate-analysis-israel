# PR Organization Plan

## PR 1: Infrastructure Abstraction Layers
**Branch**: `feat/cost-optimization-abstraction-layers`
**Files**:
- `src/services/shared/azure_storage_queue_helper.py` (NEW)
- `src/services/shared/messaging_abstraction.py` (NEW)
- `src/services/shared/database_abstraction.py` (NEW)
- `src/services/shared/cache_abstraction.py` (NEW)
- `requirements-test.txt` (NEW)
- `pytest.ini` (NEW)

**Description**: Core abstraction layers for messaging, database, and caching to support both high-cost and low-cost Azure backends.

**Tests**: Integration tests for all abstractions
**CI**: Should pass linting and unit tests

---

## PR 2: Service Updates for Abstractions
**Branch**: `feat/cost-optimization-service-updates`
**Depends on**: PR 1
**Files**:
- `src/services/ingestion-scraper-service/main.py` (MODIFIED)
- `src/services/ingestion-scraper-service/deduplication.py` (MODIFIED)
- `src/services/data-enrichment-service/main.py` (MODIFIED)
- `src/services/valuation-service/main.py` (MODIFIED)
- `src/services/agent-orchestrator-service/rag/vector_store.py` (MODIFIED)

**Description**: Update all services to use abstraction layers instead of direct Azure SDK calls.

**Tests**: Existing service tests should still pass
**CI**: Should pass linting and unit tests

---

## PR 3: Infrastructure as Code (Bicep)
**Branch**: `feat/cost-optimization-bicep`
**Files**:
- `infra/main.bicep` (MODIFIED)
- `infra/modules/storage.bicep` (MODIFIED)
- `infra/modules/container-app.bicep` (NEW)
- `infra/modules/container-registry.bicep` (NEW)
- `infra/modules/event-hubs.bicep` (NEW)
- `infra/modules/redis.bicep` (NEW)
- `infra/modules/postgres.bicep` (NEW)
- `infra/modules/key-vault.bicep` (NEW)
- `infra/modules/app-insights.bicep` (NEW)
- `infra/parameters.test.json` (NEW)
- `infra/parameters.student.json` (NEW)

**Description**: Bicep templates with conditional resource deployment for student budget optimization.

**Tests**: Bicep validation
**CI**: Bicep lint checks

---

## PR 4: Deployment Scripts and Configuration
**Branch**: `feat/cost-optimization-deployment`
**Files**:
- `scripts/deploy-to-azure.ps1` (NEW)
- `scripts/deploy-to-azure-student.ps1` (NEW)
- `scripts/setup-local-env.ps1` (NEW)
- `.env.example` (NEW)

**Description**: Deployment automation scripts for both standard and student deployments.

**Tests**: Script syntax validation
**CI**: PowerShell lint

---

## PR 5: Documentation and Testing
**Branch**: `feat/cost-optimization-docs`
**Files**:
- `docs/azure-deployment-student.md` (NEW)
- `docs/local-development.md` (NEW)
- `docs/azure-deployment.md` (NEW)
- `docs/azure-quick-start.md` (NEW)
- `docs/azure-environments.md` (NEW)
- `tests/integration/test_messaging_integration.py` (NEW)
- `tests/integration/test_database_integration.py` (NEW)
- `tests/integration/test_cache_integration.py` (NEW)
- `tests/integration/test_e2e_flow.py` (NEW)
- `README.md` (MODIFIED)

**Description**: Comprehensive documentation and integration tests.

**Tests**: Integration tests
**CI**: Docs validation

---

## Merge Order
1. PR 1 → main (abstraction layers foundation)
2. PR 2 → main (service updates, depends on PR 1)
3. PR 3 → main (infrastructure, can be parallel with PR 2)
4. PR 4 → main (deployment scripts)
5. PR 5 → main (docs and tests)

## Deployment to Azure
After all PRs are merged:
1. Run `.\scripts\deploy-to-azure-student.ps1`
2. Monitor deployment in Azure Portal
3. Test services using browser
4. Verify costs in Cost Management
