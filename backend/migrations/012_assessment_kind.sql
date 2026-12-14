-- Phase 9: assessment kind metadata on timed attempts (backward compatible).
ALTER TABLE attempts ADD COLUMN kind VARCHAR(40) NOT NULL DEFAULT '';
ALTER TABLE attempts ADD COLUMN timed INTEGER NOT NULL DEFAULT 1;
