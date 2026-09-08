"""
Purpose: Access subsystem for Bloom Watch RD -- farmer/operator registration,
         e-mail verification, and login. Passwords are Argon2id hashes; personal
         data (e-mail, phone) is AES-256-GCM encrypted at rest. Accounts persist
         to Supabase when it is reachable and to a local file otherwise.
"""
