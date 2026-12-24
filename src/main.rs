#[cfg(not(target_os = "android"))]
fn main() -> anyhow::Result<()> {
    jarvis_native::run_app()
}
