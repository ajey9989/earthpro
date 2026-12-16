# 0003 Inline tasks by default
**Decision:** jobs run in the API process unless `TASK_MODE=celery`.
**Why:** one process to run locally. **Cost:** inline jobs are lost on restart and marked failed.
