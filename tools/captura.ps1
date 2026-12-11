param([string]$Salida = "C:\Users\yeray\Documents\Proyectos\avatar-fop-mod\work\capturas\cap.png", [string]$Proceso = "afop")
# Captura la ventana del juego (Avatar: Frontiers of Pandora) aunque este en segundo plano o tapada: PrintWindow con PW_RENDERFULLCONTENT.
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W {
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc f, IntPtr l);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  public static IntPtr Mayor(uint pid) { IntPtr best = IntPtr.Zero; long bs = 0;
    EnumWindows((h, l) => { uint p; GetWindowThreadProcessId(h, out p); if (p == pid && IsWindowVisible(h)) { RECT r; GetWindowRect(h, out r); long s = (long)(r.R - r.L) * (r.B - r.T); if (s > bs) { bs = s; best = h; } } return true; }, IntPtr.Zero);
    return best; }
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; } }
"@
$dir = Split-Path $Salida; if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null }
$p = Get-Process $Proceso -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { Write-Output "sin proceso del juego"; exit 1 }
$hw = [W]::Mayor([uint32]$p.Id); if ($hw -eq [IntPtr]::Zero) { Write-Output "sin ventana del juego"; exit 1 }
$r = New-Object W+RECT; [void][W]::GetWindowRect($hw, [ref]$r)
$w = $r.R - $r.L; $h = $r.B - $r.T
$bmp = New-Object System.Drawing.Bitmap $w, $h
$g = [System.Drawing.Graphics]::FromImage($bmp); $hdc = $g.GetHdc()
$ok = [W]::PrintWindow($hw, $hdc, 2)
$g.ReleaseHdc($hdc); $g.Dispose()
$bmp.Save($Salida, [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
Write-Output "$Salida ($w x $h) PrintWindow=$ok"
