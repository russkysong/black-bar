#[cfg(unix)]
use std::os::unix::fs::OpenOptionsExt;
use std::{
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    net::{SocketAddr, TcpListener, TcpStream},
    path::PathBuf,
    process::{Child, Command, Stdio},
    time::{Duration, Instant},
};

use tauri::{Manager, WebviewUrl, WebviewWindowBuilder};

#[cfg(not(target_os = "windows"))]
const BACKEND_EXE: &str = "blackbar-backend";
#[cfg(target_os = "windows")]
const BACKEND_EXE: &str = "blackbar-backend.exe";
const BACKEND_START_TIMEOUT: Duration = Duration::from_secs(60);

struct Backend {
    child: Child,
    token_file: PathBuf,
}

impl Drop for Backend {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
        let _ = fs::remove_file(&self.token_file);
    }
}

fn main() {
    tauri::Builder::default()
        .setup(|app| {
            let port = free_port()?;
            let token = token()?;
            let backend = start_backend(app, port, &token)?;
            wait_for_backend(port)?;
            app.manage(backend);

            let url = format!("index.html?bb_api=http://127.0.0.1:{port}/api/v1#bb_token={token}");
            WebviewWindowBuilder::new(app, "main", WebviewUrl::App(url.into()))
                .title("Blackbar")
                .inner_size(1440.0, 920.0)
                .build()?;
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("failed to run Blackbar desktop shell");
}

fn repo_root() -> tauri::Result<PathBuf> {
    Ok(PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../..")
        .canonicalize()?)
}

fn free_port() -> tauri::Result<u16> {
    let listener = TcpListener::bind(("127.0.0.1", 0))?;
    Ok(listener.local_addr()?.port())
}

fn token() -> tauri::Result<String> {
    let mut bytes = [0_u8; 32];
    File::open("/dev/urandom")?.read_exact(&mut bytes)?;
    Ok(bytes.iter().map(|b| format!("{b:02x}")).collect())
}

fn start_backend(app: &tauri::App, port: u16, token: &str) -> tauri::Result<Backend> {
    let app_data = app.path().app_data_dir()?;
    let sessions = app_data.join("sessions");
    fs::create_dir_all(&sessions)?;
    let token_file = app_data.join("app-token");
    write_token_file(&token_file, token)?;

    let mut command = if let Some(backend) = bundled_backend(app) {
        Command::new(backend)
    } else {
        let repo = repo_root()?;
        let mut command = Command::new(repo.join(".venv/bin/python"));
        command
            .current_dir(repo)
            .env("PYTHONPATH", "src")
            .arg("-m")
            .arg("redactor.cli");
        command
    };

    let child = command
        .env("REDACTOR_SESSIONS_DIR", sessions)
        .env("REDACTOR_APP_TOKEN_FILE", &token_file)
        .arg("serve")
        .arg("--app-mode")
        .arg("--no-open")
        .arg("--host")
        .arg("127.0.0.1")
        .arg("--port")
        .arg(port.to_string())
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()?;
    Ok(Backend { child, token_file })
}

fn write_token_file(path: &PathBuf, token: &str) -> tauri::Result<()> {
    #[cfg(unix)]
    let mut file = OpenOptions::new()
        .write(true)
        .create(true)
        .truncate(true)
        .mode(0o600)
        .open(path)?;
    #[cfg(not(unix))]
    let mut file = OpenOptions::new()
        .write(true)
        .create(true)
        .truncate(true)
        .open(path)?;
    file.write_all(token.as_bytes())?;
    Ok(())
}

fn bundled_backend(app: &tauri::App) -> Option<PathBuf> {
    let resources = app.path().resource_dir().ok()?;
    [
        resources.join("backend").join(BACKEND_EXE),
        resources
            .join("resources")
            .join("backend")
            .join(BACKEND_EXE),
    ]
    .into_iter()
    .find(|path| path.is_file())
}

fn wait_for_backend(port: u16) -> tauri::Result<()> {
    let addr = SocketAddr::from(([127, 0, 0, 1], port));
    let deadline = Instant::now() + BACKEND_START_TIMEOUT;
    while Instant::now() < deadline {
        if health_ok(addr) {
            return Ok(());
        }
        std::thread::sleep(Duration::from_millis(150));
    }
    Err(std::io::Error::new(
        std::io::ErrorKind::TimedOut,
        "Blackbar backend did not start",
    )
    .into())
}

fn health_ok(addr: SocketAddr) -> bool {
    let Ok(mut stream) = TcpStream::connect_timeout(&addr, Duration::from_millis(250)) else {
        return false;
    };
    let _ = stream.set_read_timeout(Some(Duration::from_millis(250)));
    if stream
        .write_all(b"GET /api/v1/health HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n")
        .is_err()
    {
        return false;
    }
    let mut buf = [0_u8; 256];
    let Ok(n) = stream.read(&mut buf) else {
        return false;
    };
    String::from_utf8_lossy(&buf[..n]).starts_with("HTTP/1.1 200")
}
