"""
Comprehensive test runner for all services
"""
import subprocess
import sys
from pathlib import Path

def run_command(cmd, cwd=None):
    """Run command and return success status"""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=60
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)

def main():
    base_path = Path(__file__).parent
    results = {}
    
    print("=" * 60)
    print("RUNNING COMPREHENSIVE TEST SUITE")
    print("=" * 60)
    
    # .NET Tests
    print("\n[1/4] Running .NET Report Service Tests...")
    success, stdout, stderr = run_command(
        "dotnet test src/services/report-service/Tests/Tests.csproj --verbosity quiet",
        cwd=base_path
    )
    results["Report Service (.NET)"] = success
    if not success:
        print(f"FAILED:\n{stderr}")
    else:
        print("✅ PASSED")
    
    # Valuation Service Tests
    print("\n[2/4] Running Valuation Service Tests...")
    success, stdout, stderr = run_command(
        "py -3.12 -m pytest tests/test_valuation.py -v",
        cwd=base_path / "src/services/valuation-service"
    )
    results["Valuation Service"] = success
    if not success:
        print(f"FAILED:\n{stderr}")
    else:
        print("✅ PASSED")
    
    # Ingestion Service Tests
    print("\n[3/4] Running Ingestion Service Tests...")
    success, stdout, stderr = run_command(
        "py -3.12 -m pytest tests/test_scraper.py -v",
        cwd=base_path / "src/services/ingestion-scraper-service"
    )
    results["Ingestion Service"] = success
    if not success:
        print(f"FAILED:\n{stderr}")
    else:
        print("✅ PASSED")
    
    # Integration Tests
    print("\n[4/4] Running Integration Tests...")
    success, stdout, stderr = run_command(
        "py -3.12 -m pytest tests/integration/ -v -m 'not e2e'",
        cwd=base_path
    )
    results["Integration Tests"] = success
    if not success:
        print(f"FAILED:\n{stderr}")
    else:
        print("✅ PASSED")
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for name, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {name}")
    
    print(f"\nTotal: {passed}/{total} test suites passed")
    print("=" * 60)
    
    return 0 if passed == total else 1

if __name__ == "__main__":
    sys.exit(main())
