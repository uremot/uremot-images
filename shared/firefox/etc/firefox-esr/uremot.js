// Firefox settings for every desk with Firefox, installed to /etc/firefox-esr/uremot.js. These are the ones that
// policies.json can't set. A file of its own, because Debian's file in that folder is replaced by its updates.

// Hides the bar that says Firefox's security features may offer less protection here. It is true: a container gives
// Firefox no user namespaces, so a page is less isolated than on a normal desktop. But nobody on the desk can change
// that, and the bar would cover part of every page.
pref("security.sandbox.warn_unprivileged_namespaces", false);

// No privacy notice tab at the first start. The policies don't reach this one.
pref("datareporting.policy.firstRunURL", "");
