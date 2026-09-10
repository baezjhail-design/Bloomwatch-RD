"""
Purpose: Shared provider exceptions.
Inputs:  none.
Outputs: ProviderNotConfigured -- raised when a real provider is selected but its
         credentials are absent, so the factory can fall back to a demo provider
         instead of crashing a request.
"""
from __future__ import annotations


class ProviderNotConfigured(Exception):
    """A real provider was constructed without the credentials it needs."""
