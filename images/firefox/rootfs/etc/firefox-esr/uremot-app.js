// This App's own Firefox settings, beside the ones every desk with Firefox has (shared/firefox). Installed to
// /etc/firefox-esr/uremot-app.js. A locked one can't be changed on the desk.

// UREMOT.md promises that this desk keeps no password: no offer to save one, and no account that could bring some.
pref("signon.rememberSignons", false, locked);
pref("identity.fxaccounts.enabled", false, locked);

// What is typed stays on this desk and goes to no search engine before Enter. Trackers are blocked.
pref("browser.formfill.enable", false, locked);
pref("browser.search.suggest.enabled", false, locked);
pref("privacy.trackingprotection.enabled", true, locked);

// This desk is one window: closing its last tab must not close the browser.
pref("browser.tabs.closeWindowWithLastTab", false);

// A desk's browser is often killed with its container. After a few times Firefox would start with a dialog.
pref("toolkit.startup.max_resumed_crashes", -1);

// A site's pop-up opens as a tab. As a window it would fill the desk with no title bar, so nothing to close it with:
// Firefox gives it the role of its main window, and openbox can't tell the two apart.
pref("browser.link.open_newwindow.restriction", 0);
