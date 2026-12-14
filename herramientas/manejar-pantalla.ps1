param([string]$cmd, [int]$x = 0, [int]$y = 0, [string]$text = '')
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W {
 [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
 [DllImport("user32.dll")] public static extern void mouse_event(int f,int x,int y,int d,int e);
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
}
"@
[W]::SetProcessDPIAware() | Out-Null
$out = Join-Path $env:TEMP 'pantalla.png'
switch ($cmd) {
 'shot' {
   $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
   $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
   $g = [System.Drawing.Graphics]::FromImage($bmp)
   $g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
   $bmp.Save($out); "screen $($b.Width)x$($b.Height)"
 }
 'click' { [W]::SetCursorPos($x,$y) | Out-Null; Start-Sleep -Milliseconds 150; [W]::mouse_event(2,0,0,0,0); [W]::mouse_event(4,0,0,0,0); "clicked $x,$y" }
 'focus' { $p = Get-Process -Id $x; [W]::ShowWindow($p.MainWindowHandle, 3) | Out-Null; [W]::SetForegroundWindow($p.MainWindowHandle) | Out-Null; "focused" }
 'keys'  { [System.Windows.Forms.SendKeys]::SendWait($text); "sent" }
 'paste' { Set-Clipboard -Value $text; [System.Windows.Forms.SendKeys]::SendWait('^v'); "pasted" }
}
