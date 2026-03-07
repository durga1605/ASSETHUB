"""Utility functions for QR code generation and power consumption calculations."""


from django.conf import settings
import requests
from datetime import timedelta
from dateutil.relativedelta import relativedelta
from Core.models import CalibrationRecord

