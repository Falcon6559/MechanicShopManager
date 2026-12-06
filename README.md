# Mechanic Shop Manager

A Windows program for vehicle repair shops:

- Customer accounts with vehicles (VIN, plate, mileage, engine...) and full work history
- Invoices with parts & labor, tax, print / save as PDF, diagnostic findings
- Parts & labor catalog and parts-store directory (phone numbers, account numbers)
- OBD2 scanner page: Bluetooth Classic, Bluetooth LE and USB adapters - read VIN, trouble codes,
  live data, freeze frame, and save scans to a vehicle. Import reports from Snap-on, Matco, Autel, etc.
- Dashboard, dark theme, built-in update check

## Download

Get the latest installer from the **[Releases](../../releases/latest)** page:
`MechanicShopManager_Setup.exe` (Windows 10/11).

Your data is stored in `C:\Users\<you>\MechanicShopManager\` and is never touched by updates.
Windows may show a SmartScreen warning because the installer isn't code-signed: **More info -> Run anyway**.

## Run from source

```
pip install -r requirements.txt
python MechanicShopManager.py
```

## Build locally

Install Python and [Inno Setup 6](https://jrsoftware.org/isdl.php), then double-click `build_installer.bat`.
Releases are built automatically by GitHub Actions - see `HOW_TO_RELEASE.md`.
