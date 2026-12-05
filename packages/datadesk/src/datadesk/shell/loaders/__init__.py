"""Loaders of the checkout's TOML files, the one place `datadesk` imports pydantic.

Each loader reads a file's text with strict pydantic models private to it, and returns the
values of `datadesk.core` or `Refused`, so the core imports no pydantic (design section 12.5).
"""
