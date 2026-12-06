# How to publish an update

1. **Change the code.** On GitHub, open `MechanicShopManager.py` -> pencil icon (or "Add file > Upload files"
   to replace it with your new version) -> **Commit changes**.
2. Optionally add a line to `CHANGELOG.md` describing what changed.
3. Go to the repo's **Releases** page -> **Draft a new release**.
4. Click **Choose a tag**, type a new version such as `v1.1.0`, and choose **Create new tag on publish**.
5. Give it a title (e.g. "Version 1.1.0") and click **Publish release**.
6. Open the **Actions** tab. A build starts; after ~5 minutes `MechanicShopManager_Setup.exe` appears on that
   release's page. Anyone can download it from there.

Every time you push to `main`, the same build runs as a test, so you'll see a red X if something breaks.
Customers/shops who already installed the app can click **Settings > Check for Updates**.

Version numbers: `v1.0.1` = small fix, `v1.1.0` = new feature, `v2.0.0` = big change.
