import subprocess


def test_cleaner_runs_successfully():
    """Run cleaner container and verify exit code 0."""
    result = subprocess.run(
        ["docker", "compose", "-f", "docker-compose.test.yml",
         "run", "--rm", "cleaner"],
        capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0


def test_cleaner_logs_deletions():
    """Run cleaner and verify it logs deletion counts."""
    result = subprocess.run(
        ["docker", "compose", "-f", "docker-compose.test.yml",
         "run", "--rm", "cleaner"],
        capture_output=True, text=True, timeout=60
    )
    # Should log something about deletions (even if 0 deleted)
    output = result.stdout.lower() + result.stderr.lower()
    assert "delete" in output or "clean" in output or "purge" in output
