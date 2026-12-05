"""Schemas that the dashboard and the end-user panel share.

The two panels are separate surfaces with separate routers, but they
describe the same concepts: a scope, a role, an account, a token pair and
the standard response envelope. Those definitions live here so that the two
surfaces cannot drift apart.

Each panel keeps the schemas that belong to it alone (its own request
bodies for example) in its own module.
"""
