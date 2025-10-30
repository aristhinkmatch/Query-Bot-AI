#!/usr/bin/env python3
"""Code quality checker script"""

import subprocess
import sys
import os

def run_quality_checks():
    """Run all code quality checks"""
    print("Running code quality checks...")

    checks = [
        {
            'name': 'Linting (ruff)',
            'cmd': [sys.executable, '-m', 'ruff', 'check', 'src/', 'tests/']
        },
        {
            'name': 'Type checking (mypy)',
            'cmd': [sys.executable, '-m', 'mypy', 'src/']
        },
        {
            'name': 'Formatting check (black)',
            'cmd': [sys.executable, '-m', 'black', '--check', 'src/', 'tests/']
        }
    ]

    all_passed = True

    for check in checks:
        print(f"\n🔍 Running {check['name']}...")
        try:
            result = subprocess.run(
                check['cmd'],
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.returncode == 0:
                print(f"✅ {check['name']} passed")
                if result.stdout:
                    print(result.stdout)
            else:
                print(f"❌ {check['name']} failed")
                all_passed = False
                if result.stdout:
                    print("STDOUT:")
                    print(result.stdout)
                if result.stderr:
                    print("STDERR:")
                    print(result.stderr)

        except subprocess.TimeoutExpired:
            print(f"⏰ {check['name']} timed out")
            all_passed = False
        except Exception as e:
            print(f"💥 Error running {check['name']}: {e}")
            all_passed = False

    print(f"\n{'🎉 All quality checks passed!' if all_passed else '⚠️  Some quality checks failed!'}")
    return all_passed

if __name__ == "__main__":
    success = run_quality_checks()
    sys.exit(0 if success else 1)