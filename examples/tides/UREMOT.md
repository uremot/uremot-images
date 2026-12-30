# Port Alder tides

A tide table for one harbour: a page and a small API in Python, with nothing to install. The project is in
`/home/uremot/tides` on this UremotOS desk.

- **It's already running** at http://localhost:8000. Open it in Firefox, on this desk only.
- **After a change to `tides.py`** run `sudo supervisorctl -c /etc/uremot/supervisord.conf restart tides`. A change to
  `index.html` needs only a reload of the page.
- **Test** with `pytest`, in the project's folder. Every change needs a passing run.
- **The API** has one route, `/api/today`.
- **Its log** is `/var/log/uremot/tides.log`.
