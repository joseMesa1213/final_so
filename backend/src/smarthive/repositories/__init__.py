"""Data access: every SQL statement for a resource lives here, and nothing else does.

A repository function takes the session (`smarthive.db.executor.Executor`) and plain values, runs SQL and
returns rows. It knows nothing about HTTP, users or pages.
"""
