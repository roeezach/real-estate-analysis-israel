# GitHub Push Strategy

## Objective
Push branches to GitHub in logical order to ensure green CI from the start.

## Pre-Push Verification
- ✅ Repository created: https://github.com/roeezach/real-estate-analysis-israel
- ✅ Git remote configured
- ✅ Basic smoke tests passing locally (4/4 tests)
- ✅ CI workflow updated to run smoke tests
- ✅ All Dockerfiles exist

## Push Order

### Phase 1: Foundation (No Dependencies)
**Branch**: `feat/cost-optimization-abstraction-layers`
- Contains: Shared abstraction layers, pytest config, test requirements
- No service dependencies
- CI will: Install deps, run smoke tests
- **Risk**: LOW - Self-contained changes

**Command**:
```powershell
git checkout feat/cost-optimization-abstraction-layers
git add tests/test_smoke.py .github/workflows/ci.yml
git commit -m "test: add smoke tests and update CI workflow"
git push -u origin feat/cost-optimization-abstraction-layers
```

### Phase 2: Service Updates (Depends on Phase 1)
**Branch**: `feat/cost-optimization-service-updates`
- Contains: Service code updates to use abstractions
- Depends on: abstraction layers from Phase 1
- CI will: Build services, run existing unit tests
- **Risk**: MEDIUM - Services need abstraction layers

**Command**:
```powershell
git checkout feat/cost-optimization-service-updates  
git push -u origin feat/cost-optimization-service-updates
```

### Phase 3: Infrastructure (Independent)
**Branch**: `feat/cost-optimization-bicep`
- Contains: Bicep IaC templates
- No code dependencies
- CI will: Lint Bicep files
- **Risk**: LOW - Infrastructure only

**Command**:
```powershell
git checkout feat/cost-optimization-bicep
git push -u origin feat/cost-optimization-bicep
```

### Phase 4: Deployment Scripts (Depends on Phase 3)
**Branch**: `feat/cost-optimization-deployment`
- Contains: PowerShell deployment scripts
- References Bicep from Phase 3
- CI will: Validate PowerShell syntax
- **Risk**: LOW - Scripts only

**Command**:
```powershell
git checkout feat/cost-optimization-deployment
git push -u origin feat/cost-optimization-deployment
```

### Phase 5: Documentation (Independent)
**Branch**: `feat/cost-optimization-docs`
- Contains: Documentation and guides
- No code dependencies
- CI will: Validate markdown
- **Risk**: VERY LOW - Docs only

**Command**:
```powershell
git checkout feat/cost-optimization-docs
git push -u origin feat/cost-optimization-docs
```

## After Pushing

1. Create PRs in order:
   - PR #1: abstraction-layers → main
   - PR #2: service-updates → main (after #1 merged)
   - PR #3: bicep → main (can be parallel with #1/#2)
   - PR #4: deployment → main (after #3 merged)
   - PR #5: docs → main (can be anytime)

2. Monitor CI status for each PR

3. Merge when green ✅

## Expected CI Results

All branches should show:
- ✅ Python tests passing (smoke tests)
- ✅ Bicep validation passing (for infra branch)
- ✅ .NET build passing (for branches touching report-service)

## Rollback Plan

If any push fails:
```powershell
git push origin --delete <branch-name>
# Fix issues locally
# Re-push
```
