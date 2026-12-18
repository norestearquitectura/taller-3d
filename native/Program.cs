// Taller 3D - app nativa de Windows (noreste ARQ.)
// Ventana burbuja de 8x8 cm, sin marco y siempre encima, en la esquina inferior derecha.
// Muestra ../index.html en WebView2; Bridge atiende las llamadas de bridge.js (archivos, explorador,
// bandeja, atajo global) con APIs nativas de Windows.
using System.Diagnostics;
using System.Drawing.Drawing2D;
using System.Runtime.InteropServices;
using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace Taller3D;

static class Program
{
    [STAThread]
    static void Main()
    {
        using var mutex = new Mutex(true, "noreste.Taller3D", out bool first);
        if (!first) return; // una sola burbuja
        ApplicationConfiguration.Initialize();
        Application.Run(new Bubble());
    }
}

// Boton ↓ nativo, encima del de la pagina: clic = copiar a Descargas; arrastrar = soltar el archivo
// en SketchUp, Rhino, D5 o el Explorador (arrastre OLE de Windows, como desde una carpeta).
class DragButton : Control
{
    public string FilePath = "";
    public event Action Clicked;
    Point down; bool dragging;

    public DragButton()
    {
        SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
        BackColor = Color.White; Cursor = Cursors.Hand;
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; g.SmoothingMode = SmoothingMode.AntiAlias; g.Clear(Color.White);
        using var ink = new SolidBrush(Color.FromArgb(26, 26, 26));
        g.FillEllipse(ink, 0.5f, 0.5f, Width - 1.5f, Height - 1.5f);
        float s = Width / 28f * 14f / 16f, o = (Width - 16 * s) / 2f; // icono 16x16 centrado (mismo trazo que el svg)
        PointF P(float x, float y) => new(o + x * s, o + y * s);
        using var pen = new Pen(Color.White, 1.3f * s) { StartCap = LineCap.Round, EndCap = LineCap.Round, LineJoin = LineJoin.Round };
        g.DrawLine(pen, P(8, 2), P(8, 10));
        g.DrawLines(pen, new[] { P(4.5f, 7), P(8, 10.5f), P(11.5f, 7) });
        g.DrawLine(pen, P(3, 13.5f), P(13, 13.5f));
    }

    protected override void OnMouseDown(MouseEventArgs e) { if (e.Button == MouseButtons.Left) { down = e.Location; dragging = false; } }

    protected override void OnMouseMove(MouseEventArgs e)
    {
        if (e.Button != MouseButtons.Left || dragging || !File.Exists(FilePath)) return;
        if (Math.Abs(e.X - down.X) + Math.Abs(e.Y - down.Y) < 5) return;
        dragging = true;
        DoDragDrop(new DataObject(DataFormats.FileDrop, new[] { FilePath }), DragDropEffects.Copy);
    }

    protected override void OnMouseUp(MouseEventArgs e)
    {
        if (e.Button == MouseButtons.Left && !dragging && ClientRectangle.Contains(e.Location)) Clicked?.Invoke();
        dragging = false;
    }
}

class Bubble : Form
{
    const int SIZE_DIP = 302, RADIUS_DIP = 24, MARGIN_DIP = 10;
    readonly WebView2 web = new() { Dock = DockStyle.Fill };
    readonly NotifyIcon tray = new() { Text = "Taller 3D", Visible = false };
    readonly Dictionary<int, string> hotkeys = new();
    readonly DragButton dl = new() { Visible = false };

    public Bubble()
    {
        Text = "Taller 3D";
        FormBorderStyle = FormBorderStyle.None;
        TopMost = true;
        ShowInTaskbar = true;
        StartPosition = FormStartPosition.Manual;
        BackColor = Color.White;
        Controls.Add(web);
        Controls.Add(dl); dl.BringToFront();
        dl.Clicked += () => Post("dl.click");
        try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }
        tray.Icon = Icon;
        tray.MouseClick += (_, e) => { if (e.Button == MouseButtons.Left) ShowBubble(); };
        Load += async (_, _) => { Place(); await Init(); };
        DpiChanged += (_, _) => Place();
        FormClosing += (_, _) => { tray.Visible = false; for (int i = 1; i <= hotkeys.Count; i++) UnregisterHotKey(Handle, i); };
    }

    int Dip(int v) => (int)Math.Round(v * DeviceDpi / 96.0);

    int sizeDip = SIZE_DIP;
    // anchor: a la esquina inferior derecha; pin: cambia el tamano dejando fija esa esquina (la burbuja crece desde arriba a la izquierda)
    JsonObject Place(JsonNode p = null)
    {
        var o = p as JsonObject;
        if (o?["width"] is JsonNode w) sizeDip = Math.Clamp((int)Math.Round(w.GetValue<double>()), 150, 1200);
        var wa = Screen.FromControl(this).WorkingArea; // excluye la barra de tareas
        int s = Dip(sizeDip), m = Dip(MARGIN_DIP);
        if (o != null && o.ContainsKey("pin")) { var r = Bounds; Bounds = new Rectangle(r.Right - s, r.Bottom - s, s, s); }
        else Bounds = new Rectangle(wa.Right - s - m, wa.Bottom - s - m, s, s);
        return new JsonObject { ["width"] = sizeDip, ["height"] = sizeDip };
    }

    // Esquinas redondeadas, borde negro y sombra nativos de Windows 11 (antialiasing del sistema).
    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        int round = 2, border = 0x001A1A1A; // DWMWCP_ROUND; COLORREF 0x00BBGGRR
        DwmSetWindowAttribute(Handle, 33, ref round, sizeof(int));
        DwmSetWindowAttribute(Handle, 34, ref border, sizeof(int));
    }

    void ShowBubble() { Show(); WindowState = FormWindowState.Normal; Activate(); }

    async Task Init()
    {
        var data = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Taller3D", "WebView2");
        var env = await CoreWebView2Environment.CreateAsync(null, data);
        await web.EnsureCoreWebView2Async(env);
        var cw = web.CoreWebView2;
        cw.Settings.AreDevToolsEnabled = Debugger.IsAttached;
        cw.Settings.IsStatusBarEnabled = false;
        cw.Settings.AreDefaultContextMenusEnabled = false;
        var appDir = Path.Combine(AppContext.BaseDirectory, "app");
        cw.SetVirtualHostNameToFolderMapping("taller3d.app", appDir, CoreWebView2HostResourceAccessKind.Allow);
        await cw.AddScriptToExecuteOnDocumentCreatedAsync(File.ReadAllText(Path.Combine(appDir, "bridge.js")));
        cw.WebMessageReceived += async (_, e) => await OnMessage(e.WebMessageAsJson);
        // Sin internet: three.js y la fuente Inter se sirven desde app\vendor (mismas URLs que usa index.html).
        var vendor = Path.Combine(appDir, "vendor");
        foreach (var host in new[] { "cdn.jsdelivr.net", "fonts.googleapis.com", "fonts.gstatic.com" })
            cw.AddWebResourceRequestedFilter($"https://{host}/*", CoreWebView2WebResourceContext.All);
        cw.WebResourceRequested += (_, e) =>
        {
            var u = new Uri(e.Request.Uri);
            var local = Path.Combine(vendor, u.Host, Uri.UnescapeDataString(u.AbsolutePath).TrimStart('/').Replace('/', '\\'));
            if (!File.Exists(local)) return; // si no esta local, va a la red
            var mime = Path.GetExtension(local) switch { ".js" => "text/javascript", ".woff2" => "font/woff2", _ => "text/css" };
            e.Response = cw.Environment.CreateWebResourceResponse(File.OpenRead(local), 200, "OK", $"Content-Type: {mime}\nAccess-Control-Allow-Origin: *");
        };
        cw.NavigationStarting += (_, e) => { if (!e.Uri.StartsWith("https://taller3d.app/")) { e.Cancel = true; Open(e.Uri); } };
        cw.NewWindowRequested += (_, e) => { e.Handled = true; Open(e.Uri); };
        cw.Navigate("https://taller3d.app/index.html");
    }

    static void Open(string target) => Process.Start(new ProcessStartInfo(target) { UseShellExecute = true });
    static string Exp(string p) => p.StartsWith("~") ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), p[1..].TrimStart('/', '\\')) : p;

    async Task OnMessage(string json)
    {
        var msg = JsonNode.Parse(json)!.AsObject();
        int id = (int)msg["id"]!;
        var a = msg["args"]?.AsArray() ?? new JsonArray();
        string S(int i) => a.Count > i ? a[i]?.GetValue<string>() : null;
        var reply = new JsonObject { ["id"] = id };
        try
        {
            object result = await Dispatch((string)msg["method"]!, a, S);
            reply["ok"] = true;
            reply["result"] = result == null ? null : JsonSerializer.SerializeToNode(result);
        }
        catch (Exception ex)
        {
            reply["ok"] = false;
            reply["error"] = ex switch
            {
                FileNotFoundException or DirectoryNotFoundException => "ENOENT: " + ex.Message,
                UnauthorizedAccessException => "EPERM: " + ex.Message,
                IOException when ex.HResult == unchecked((int)0x80070020) => "EBUSY: " + ex.Message,
                _ => "EIO: " + ex.Message
            };
        }
        web.CoreWebView2.PostWebMessageAsJson(reply.ToJsonString());
    }

    async Task<object> Dispatch(string m, JsonArray a, Func<int, string> S)
    {
        switch (m)
        {
            case "fs.readFile":
                {
                    var p = Exp(S(0));
                    return S(1) == "utf8" ? await File.ReadAllTextAsync(p) : Convert.ToBase64String(await File.ReadAllBytesAsync(p));
                }
            case "fs.writeFile":
                {
                    var p = Exp(S(0)); Directory.CreateDirectory(Path.GetDirectoryName(p)!);
                    if (S(2) == "base64") await File.WriteAllBytesAsync(p, Convert.FromBase64String(S(1)));
                    else await File.WriteAllTextAsync(p, S(1), new System.Text.UTF8Encoding(false));
                    return null;
                }
            case "fs.exists": { var p = Exp(S(0)); return File.Exists(p) || Directory.Exists(p); }
            case "fs.readdir":
                return new DirectoryInfo(Exp(S(0))).EnumerateFileSystemInfos().Select(i => new
                {
                    name = i.Name,
                    isFile = i is FileInfo,
                    isDirectory = i is DirectoryInfo,
                    isSymbolicLink = i.Attributes.HasFlag(FileAttributes.ReparsePoint)
                }).ToList();
            case "fs.stat":
                {
                    var p = Exp(S(0));
                    FileSystemInfo i = Directory.Exists(p) ? new DirectoryInfo(p) : new FileInfo(p);
                    if (!i.Exists) throw new FileNotFoundException(p);
                    double ms(DateTime d) => (d.ToUniversalTime() - DateTime.UnixEpoch).TotalMilliseconds;
                    return new { size = i is FileInfo f ? f.Length : 0, mtimeMs = ms(i.LastWriteTime), ctimeMs = ms(i.CreationTime), birthtimeMs = ms(i.CreationTime), isFile = i is FileInfo, isDirectory = i is DirectoryInfo, isSymbolicLink = false };
                }
            case "fs.mkdir": Directory.CreateDirectory(Exp(S(0))); return null;
            case "fs.copyFile": File.Copy(Exp(S(0)), Exp(S(1)), true); return null;
            case "fs.rename": File.Move(Exp(S(0)), Exp(S(1)), true); return null;
            case "shell.openPath": Open(Exp(S(0))); return null;
            case "shell.showItemInFolder": Process.Start("explorer.exe", $"/select,\"{Exp(S(0))}\""); return null;
            case "shell.trashItem":
                {
                    var p = Exp(S(0));
                    if (Directory.Exists(p)) Microsoft.VisualBasic.FileIO.FileSystem.DeleteDirectory(p, Microsoft.VisualBasic.FileIO.UIOption.OnlyErrorDialogs, Microsoft.VisualBasic.FileIO.RecycleOption.SendToRecycleBin);
                    else Microsoft.VisualBasic.FileIO.FileSystem.DeleteFile(p, Microsoft.VisualBasic.FileIO.UIOption.OnlyErrorDialogs, Microsoft.VisualBasic.FileIO.RecycleOption.SendToRecycleBin);
                    return null;
                }
            case "os.homedir": return Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            case "native.pickFolder":
                {
                    using var dlg = new FolderBrowserDialog { Description = "Carpeta donde se guardan los modelos", UseDescriptionForTitle = true, SelectedPath = S(0) ?? "" };
                    return dlg.ShowDialog(this) == DialogResult.OK ? dlg.SelectedPath : "";
                }
            case "native.open3D": Open(Exp(S(0))); return null;
            case "file.drag": // arrastre nativo de Windows: el archivo se suelta en cualquier programa
                {
                    var p = Exp(S(0)); if (!File.Exists(p)) throw new FileNotFoundException(p);
                    ReleaseCapture();
                    DoDragDrop(new DataObject(DataFormats.FileDrop, new[] { p }), DragDropEffects.Copy);
                    return null;
                }
            case "dl.set":
                {
                    var o = a[0]!.AsObject();
                    double k = DeviceDpi / 96.0;
                    int px(string n) => (int)Math.Round((double)o[n]! * k);
                    dl.FilePath = (string)o["path"] ?? "";
                    dl.Bounds = new Rectangle(px("x"), px("y"), px("w"), px("h"));
                    dl.Visible = (bool)o["visible"]!;
                    dl.BringToFront(); dl.Invalidate();
                    return null;
                }
            case "child.exec":
                {
                    var psi = new ProcessStartInfo("cmd.exe", "/d /s /c \"" + S(0) + "\"") { RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false, CreateNoWindow = true, StandardOutputEncoding = System.Text.Encoding.UTF8 };
                    using var pr = Process.Start(psi)!;
                    var o = pr.StandardOutput.ReadToEndAsync(); var e = pr.StandardError.ReadToEndAsync();
                    await pr.WaitForExitAsync();
                    return new { stdout = await o, stderr = await e, code = pr.ExitCode, signal = (string)null, truncated = false };
                }
            case "window.place": return Place(a.Count > 0 ? a[0] : null);
            case "window.show": ShowBubble(); return null;
            case "window.hide": Hide(); return null;
            case "window.drag": ReleaseCapture(); SendMessage(Handle, 0xA1, 2, 0); return null;
            case "app.quit": Close(); return null;
            case "app.setIcon": { var ic = IconFromDataUrl(S(0)); if (ic != null) { Icon = ic; tray.Icon = ic; } return null; }
            case "tray.set": SetTray(a[0]!.AsObject()); return null;
            case "tray.remove": tray.Visible = false; return null;
            case "hotkey.register": return RegisterHk(S(0));
            case "notify": tray.ShowBalloonTip(3000, "Taller 3D", S(0), ToolTipIcon.None); return null;
            default: throw new NotSupportedException("ENOSYS: " + m);
        }
    }

    void Post(string ev) => web.CoreWebView2?.PostWebMessageAsJson(new JsonObject { ["event"] = ev }.ToJsonString());

    void SetTray(JsonObject o)
    {
        var ic = IconFromDataUrl((string)o["icon"]); if (ic != null) tray.Icon = ic;
        var tip = (string)o["tip"]; tray.Text = string.IsNullOrEmpty(tip) ? "Taller 3D" : tip[..Math.Min(tip.Length, 60)];
        var menu = new ContextMenuStrip();
        foreach (var n in o["menu"]!.AsArray())
        {
            if ((bool?)n!["separator"] == true) { menu.Items.Add(new ToolStripSeparator()); continue; }
            var key = (string)n["key"];
            menu.Items.Add((string)n["label"], null, (_, _) => Post(key));
        }
        menu.Items.Add(new ToolStripSeparator());
        menu.Items.Add("Salir", null, (_, _) => Close());
        tray.ContextMenuStrip = menu;
        tray.Visible = true;
    }

    static Icon IconFromDataUrl(string url)
    {
        if (string.IsNullOrEmpty(url) || !url.Contains(",")) return null;
        try { using var ms = new MemoryStream(Convert.FromBase64String(url[(url.IndexOf(',') + 1)..])); using var bmp = new Bitmap(ms); return Icon.FromHandle(bmp.GetHicon()); }
        catch { return null; }
    }

    bool RegisterHk(string acc)
    {
        uint mods = 0x4000; // MOD_NOREPEAT
        Keys key = Keys.None;
        foreach (var part in acc.Split('+'))
        {
            switch (part.Trim().ToLowerInvariant())
            {
                case "cmdorctrl": case "ctrl": case "control": case "commandorcontrol": mods |= 0x2; break;
                case "shift": mods |= 0x4; break;
                case "alt": mods |= 0x1; break;
                default:
                    var k = part.Trim();
                    key = k.Length == 1 && char.IsDigit(k[0]) ? Keys.D0 + (k[0] - '0') : Enum.TryParse<Keys>(k, true, out var kk) ? kk : Keys.None;
                    break;
            }
        }
        if (key == Keys.None) return false;
        int id = hotkeys.Count + 1;
        if (!RegisterHotKey(Handle, id, mods, (uint)key)) return false;
        hotkeys[id] = "hk:" + acc;
        return true;
    }

    protected override void WndProc(ref Message m)
    {
        if (m.Msg == 0x0312 && hotkeys.TryGetValue((int)m.WParam, out var ev)) { ShowBubble(); Post(ev); }
        base.WndProc(ref m);
    }

    [DllImport("user32.dll")] static extern bool RegisterHotKey(IntPtr h, int id, uint mods, uint vk);
    [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr h, int id);
    [DllImport("user32.dll")] static extern bool ReleaseCapture();
    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int attr, ref int val, int size);
    [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h, int msg, int w, int l);
}
