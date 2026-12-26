#!/bin/sh
# Set SD_OFFICE_PYTHON when this lab uses a dedicated environment.
set -eu
exec "${SD_OFFICE_PYTHON:-python3}" -B "$@"
