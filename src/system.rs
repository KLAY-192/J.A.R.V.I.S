use sysinfo::System;
use std::{thread, time::Duration};

pub fn stats() -> (String, String) {
    let mut system = System::new_all();
    system.refresh_cpu_usage();
    thread::sleep(Duration::from_millis(120));
    system.refresh_cpu_usage();
    system.refresh_memory();
    let cpu = format!("{:.0}%", system.global_cpu_usage());
    let total = system.total_memory();
    let ram = if total == 0 { "--".into() } else {
        format!("{:.0}%", system.used_memory() as f64 * 100.0 / total as f64)
    };
    (cpu, ram)
}
pub fn execute(command: &str) -> Result<String, String> {
    #[cfg(target_os = "windows")]
    {
        use std::process::Command;
        let (program, args): (&str, &[&str]) = match command {
            "open_notepad" => ("notepad.exe", &[]),
            "open_calculator" => ("calc.exe", &[]),
            "open_explorer" => ("explorer.exe", &[]),
            "lock_windows" => ("rundll32.exe", &["user32.dll,LockWorkStation"]),
            _ => return Err("الأمر غير موجود في القائمة الآمنة.".into()),
        };
        Command::new(program).args(args).spawn().map_err(|_| "تعذر تنفيذ الأمر على Windows.".to_string())?;
        return Ok("تم إرسال الأمر إلى Windows.".into());
    }
    #[cfg(not(target_os = "windows"))]
    {
        let _ = command;
        Err("هذا الأمر متاح على Windows فقط.".into())
    }
}
