# In production this would be run by a scheduler (cron / GitHub Actions / Task Scheduler); here it is simulated.
from core.digest import run_digest


if __name__ == "__main__":
    print(run_digest())
