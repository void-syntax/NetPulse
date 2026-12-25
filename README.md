# ⚡ NetPulse

![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python)
![Version](https://img.shields.io/badge/version-1.6-orange)
![Status](https://img.shields.io/badge/status-in%20progress-yellow)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightyellow)
![License](https://img.shields.io/badge/license-MIT-green)


## 📸 Screenshots

### NetPulse Dashboard

![NetPulse dashboard](images/dashboard.png)

### Prometheus Metrics

![Prometheus metrics](images/prometheus.png)

### Grafana Dashboard

![Grafana dashboard](images/grafana.png)


**NetPulse** is a lightweight network diagnostic tool written in Python, with a command-line interface and a small self-hosted web dashboard.

It allows you to check host availability, measure approximate response latency, continuously monitor a host, resolve domain names to IP addresses, and view live checks in a browser. NetPulse can also expose Prometheus metrics for visualization in Grafana.

> 📢 **Pre-release (v1.6):**
> Added network diagnostics with the `diagnose` command.

<!-- 

> 🚧 **NetPulse is currently under active development.**
>
> The current version is functional and can be used, but new features, improvements, and refinements are still being added.

---

-->

## ✨ Features

- 🩺 Diagnose network connectivity, including router, internet IP, and site/port checks with `diagnose`
- 📡 Ping a host and check its availability
- 🎨 Modern and clean terminal UI powered by **Rich** (styled panels, tables, and colors)
- ⏱️ Measure approximate response latency
- 📊 Calculate packet loss
- 🔄 Continuously monitor a host
- 🌐 Resolve domain names to IP addresses
- 📁 Auto-export reports directly to a dedicated `data/` directory (JSON / CSV)
- 🖥️ Windows, Linux, and macOS support
- ⚙️ Configurable request count, intervals, and timeout
- 💻 Simple command-line interface
- 🌐 Local web dashboard with live target checks
- 📈 Prometheus-compatible `/metrics` endpoint
- 📊 Docker Compose integration with Prometheus and Grafana, including a provisioned starter dashboard

---

## 🧠 How It Works

NetPulse uses Python's standard library together with the operating system's `ping` command, beautifully rendered with `rich`.

### Ping

When you run:

```bash
python src/netpulse.py ping google.com
```

NetPulse:

1. Detects the operating system (Windows, Linux, or macOS).
2. Builds the appropriate `ping` command with the correct flags and timeout units for that OS.
3. Sends one ping request per check.
4. Measures the execution time using `time.perf_counter()`.
5. Determines whether the request succeeded.
6. Calculates packet loss.
7. Displays styled summary panels in the terminal.

The basic process looks like this:

```text
Host
  │
  ▼
Send ping request
  │
  ├── Success ──► Measure latency
  │
  └── Failure ──► Count as lost packet
  │
  ▼
Calculate statistics
  │
  ▼
Display styled results
```

### Cross-platform flags

The `ping` utility differs between operating systems, so NetPulse adapts automatically:

| OS | Count flag | Timeout flag | Timeout unit |
|---|---|---|---|
| Windows | `-n` | `-w` | milliseconds |
| Linux | `-c` | `-W` | seconds |
| macOS | `-c` | `-W` | milliseconds |

You always pass the timeout in **seconds** with `-t`, and NetPulse converts it for your system.

### Monitor

The `monitor` command repeatedly checks a host at a specified interval.

```bash
python src/netpulse.py monitor google.com -i 5
```

The host is checked every 5 seconds until the requested number of checks is completed or `Ctrl+C` is pressed.

### DNS

The `dns` command uses Python's `socket` module to resolve a domain name to an IP address.

```bash
python src/netpulse.py dns google.com
```

### Check

The `check` command measures your own connection latency by pinging Cloudflare DNS (`1.1.1.1`).

```bash
python src/netpulse.py check
```

---

## 🚀 Installation

### Requirements

- Python 3.x
- Windows, Linux, or macOS
- Network connection

Clone the repository:

```bash
git clone https://github.com/void-syntax/NetPulse.git
cd NetPulse
```

Install dependencies:

```bash
pip install -r requirements.txt
```

The CLI script is located at `src/netpulse.py`:

```bash
python src/netpulse.py ping google.com
```

---

## 🛠️ Usage

### Web Dashboard

Start the local dashboard from the repository root:

```bash
python src/dashboard.py
```

Open `http://127.0.0.1:8000`. The default monitored targets are `1.1.1.1` and `google.com`. The dashboard checks them periodically and serves the latest values at `http://127.0.0.1:8000/metrics` for Prometheus to scrape. The web dashboard has no login; keep it on a trusted network.

### Prometheus and Grafana with Docker Compose

NetPulse includes a Docker Compose setup that runs NetPulse, Prometheus, and Grafana together. Prometheus scrapes NetPulse at `netpulse:8000/metrics`. Grafana is provisioned with Prometheus as its data source and a starter NetPulse dashboard.

Requirements: Docker Engine and Docker Compose, or Docker Desktop with Compose enabled. On Linux/Kali, from the repository root run:

```bash
cp .env.example .env
mkdir -p secrets
read -rsp "Grafana admin password: " GRAFANA_PASSWORD
printf '\n'
printf '%s' "$GRAFANA_PASSWORD" > secrets/grafana_admin_password.txt
unset GRAFANA_PASSWORD
sudo docker compose up -d --build
```

If your Linux user can run Docker without `sudo`, omit it. Open:

- NetPulse: `http://localhost:8000`
- Prometheus targets: `http://localhost:9090/targets`
- Grafana: `http://localhost:3000` (username `admin`; use the password you entered)

In Prometheus, confirm the `netpulse` target is **UP**. In Grafana, open the **NetPulse** folder and its **NetPulse Home Network** dashboard. First metrics may take one scrape interval to appear. Stop the stack with `sudo docker compose down`; this preserves the named data volumes. Avoid `docker compose down -v` unless you intend to delete stored Prometheus and Grafana data.

The local `.env` and `secrets/grafana_admin_password.txt` contain machine-specific settings or credentials. Keep them out of Git. The sample `.env.example` is safe to commit. Do not expose the dashboard, Prometheus, or Grafana directly to the public internet without suitable access controls and HTTPS.

### Ping a Host

```bash
python src/netpulse.py ping google.com
```

### Specify Request Count

```bash
python src/netpulse.py ping google.com -c 10
```

### Specify Interval

```bash
python src/netpulse.py ping google.com -i 2
```

### Specify Timeout

Set how many seconds to wait for each reply (default: 2):

```bash
python src/netpulse.py ping google.com -t 5
```

### Monitor a Host

```bash
python src/netpulse.py monitor google.com
```

Monitor with a custom interval:

```bash
python src/netpulse.py monitor google.com -i 5
```

Monitor with a specific number of checks:

```bash
python src/netpulse.py monitor google.com -c 20
```

Monitor with a custom timeout:

```bash
python src/netpulse.py monitor google.com -t 3
```

Press `Ctrl+C` to stop monitoring.

### DNS Lookup

```bash
python src/netpulse.py dns google.com
```

### Check Your Connection

```bash
python src/netpulse.py check -c 6 -t 3
```

### Command Reference

| Command | Required | Optional flags |
|---|---|---|
| `ping` | `host` | `-c`, `-i`, `-t`, `-o`, `-p` |
| `monitor` | `host` | `-i`, `-t`, `-c`, `-o`, `-p` |
| `dns` | `domain` | `-o`, `-p` |
| `check` | none | `-c`, `-i`, `-t`, `-o`, `-p` |
| `diagnose` | `gateway` | `-s` / `--site`, `--port`, `--ip`, `-t` / `--timeout`, `-o`, `-p` |

| Flag | Description | Default |
|---|---|---|
| `-c`, `--count` | Number of requests / checks | `4` (`0` = endless for `monitor`) |
| `-i`, `--interval` | Seconds between requests | `1.0` (`5.0` for `monitor`) |
| `-t`, `--timeout` | Seconds to wait for each reply | `2` |
| `-o`, `--output` | Output file (`.json` or `.csv`) | none |
| `-p`, `--path` | Custom folder for the output file | `data/` |

Run `python src/netpulse.py <command> -h` to see the options for any command.

### Save Results to JSON or CSV

You can export results using `-o/--output`. By default, files are saved directly into the project's `data/` directory:

#### JSON export

```bash
python src/netpulse.py ping google.com -c 4 -o results.json
python src/netpulse.py dns google.com -o dns-results.json
```

#### CSV export

```bash
python src/netpulse.py ping google.com -c 4 -o results.csv
python src/netpulse.py monitor google.com -c 5 -i 2 -o monitor.csv
```

You can also specify a custom path using `-p/--path`:

```bash
python src/netpulse.py ping google.com -c 4 -o results.json -p ./reports
```

---

## 🧰 Built With

| Module / Package | Purpose |
|---|---|
| `rich` | Terminal styling, styled panels, and formatted output |
| `argparse` | Command-line interface |
| `subprocess` | Execute system ping commands |
| `socket` | DNS resolution |
| `time` | Latency measurement and intervals |
| `statistics` | Statistical calculations |
| `platform` | Operating system detection |
| `pathlib` | Cross-platform file path resolution |

---

## 🗺️ Roadmap

NetPulse is still under active development.

### Current

- [x] CLI interface
- [x] Rich terminal UI (panels and colored output)
- [x] Host pinging
- [x] Minimum, average, and maximum latency statistics
- [x] Packet loss calculation
- [x] Host monitoring
- [x] DNS lookup
- [x] Windows/Linux/macOS support
- [x] JSON export
- [x] CSV export
- [x] Automatic saving to `data/` folder
- [x] macOS full support and flag adjustments (`-t/--timeout`)
- [x] Local web dashboard preview
- [x] Prometheus metrics endpoint and Docker Compose/Grafana starter integration
- [x] Improved latency accuracy (ICMP socket / output parsing)

### Planned

- [ ] Real-time live dashboards via Rich Live
- [ ] Multiple host monitoring
- [ ] Configuration file support
- [ ] Persistent custom target configuration for the web dashboard

---

## 🔐 Responsible Use

NetPulse is intended for network diagnostics and monitoring of systems you own or have permission to test.

Do not use it to interfere with, overload, or disrupt systems without authorization.

---

## 👨‍💻 Author

**Asim Mammadrzayev**

Computer Engineering Student interested in programming, networking, and cybersecurity.

---

## 📄 License

This project is licensed under the MIT License.
