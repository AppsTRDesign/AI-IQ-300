"""Workflow Studio: drag-and-drop automations over the app's own tools.

A workflow is a graph: one trigger node (manual, daily time, interval, cron), then AI prompt, tool, condition, delay
and notify nodes joined by edges. The engine runs it in dependency order with {{node.output}} templates, the
scheduler starts the timed ones, and every node reports its state live on the event bus (topic "workflow").

- store.py      workflows.json and the run history
- nodes.py      the node catalogue (built-in types + every registry tool) and graph checks
- engine.py     running a workflow: order, templates, retries, timeouts, approvals, stop
- schedule.py   daily / interval / cron triggers and the background loop
- templates.py  ready-made workflows
- api.py        /api/workflows
"""
