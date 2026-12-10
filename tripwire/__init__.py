"""TripWire measurement harness.

Runs invented payloads against the read-only LeadSage copy, scores each run pass/fail, and
writes one stamped result CSV per attack. The copy is imported by path, never edited; a
before/after file snapshot proves each run left it untouched.
"""
