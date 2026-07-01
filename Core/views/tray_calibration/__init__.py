# Tray Calibration view package.
# Import all public views so urls.py can use a single import.

from .calibrate import calibrate_tray, tray_cleaning_history  # noqa: F401
from .sub_masters import (  # noqa: F401
    tray_cleaned_by_create,
    tray_cleaned_by_delete,
    tray_cleaned_by_list,
    tray_cleaned_by_update,
    tray_location_create,
    tray_location_delete,
    tray_location_list,
    tray_location_update,
    tray_master_data,
    tray_status_create,
    tray_status_delete,
    tray_status_list,
    tray_status_update,
    tray_type_create,
    tray_type_delete,
    tray_type_list,
    tray_type_update,
)
from .tray_master import (  # noqa: F401
    add_tray_calibration,
    check_tray_no,
    delete_tray_calibration,
    edit_tray_calibration,
    tray_calibration_list,
)
