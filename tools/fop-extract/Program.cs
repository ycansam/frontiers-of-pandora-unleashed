// Uso: fop-extract <juego> list [filtro]            -> lista assets (filtro = texto contenido)
//      fop-extract <juego> dump <filtro> <salida>   -> extrae assets que coinciden
using Galanthus;

if (args.Length < 2) { Console.WriteLine("fop-extract <juego> list [filtro] | dump <filtro> <salida>"); return 1; }
// Clave DES/IV en hex por variables de entorno FOP_KEY / FOP_IV
var envKey = Environment.GetEnvironmentVariable("FOP_KEY");
var envIv = Environment.GetEnvironmentVariable("FOP_IV");
if (!string.IsNullOrEmpty(envKey) && !string.IsNullOrEmpty(envIv))
{
    var keyBytes = Convert.FromHexString(envKey);
    for (int i = 0; i < keyBytes.Length; i++) // DES ignora el bit de paridad; OpenSSL exige paridad impar
        if (System.Numerics.BitOperations.PopCount(keyBytes[i]) % 2 == 0) keyBytes[i] ^= 1;
    KeyManager.Key = new StreamUtils.Block<byte>(keyBytes.AsSpan());
    KeyManager.Iv = new StreamUtils.Block<byte>(Convert.FromHexString(envIv).AsSpan());
    KeyManager.KeyBytes = keyBytes;
    KeyManager.IvBytes = Convert.FromHexString(envIv);
}
if (!GameManager.LoadGame(args[0], Platform.Pc)) { Console.WriteLine("No se pudo cargar el juego."); return 2; }

var all = GameManager.GetAssetListing() ?? new List<string>();
string filter = args.Length > 2 ? args[2] : "";
var hits = all.Where(a => a.Contains(filter, StringComparison.OrdinalIgnoreCase)).ToList();

if (args[1] == "list")
{
    Console.WriteLine($"Total assets: {all.Count}; coinciden: {hits.Count}");
    foreach (var a in hits.Take(args.Length > 3 ? int.Parse(args[3]) : 200)) Console.WriteLine(a);
    return 0;
}
if (args[1] == "sample" && args.Length > 3)
{
    // fop-extract <juego> sample <por_extension> <salida>: extrae N muestras repartidas de cada extensión
    int per = int.Parse(args[2]), done = 0, failed = 0;
    foreach (var group in all.GroupBy(a => Path.GetExtension(a).ToLowerInvariant()))
    {
        var items = group.ToList();
        var picks = Enumerable.Range(0, Math.Min(per, items.Count))
            .Select(i => items[(int)((long)i * (items.Count - 1) / Math.Max(1, per - 1))]).Distinct();
        foreach (var a in picks)
        {
            try
            {
                using var data = GameManager.GetAssetData(a);
                if (data is null) { failed++; continue; }
                var path = Path.Combine(args[3], a.TrimStart('/', (char)92).Replace(':', '_'));
                Directory.CreateDirectory(Path.GetDirectoryName(path)!);
                File.WriteAllBytes(path, data.ToArray());
                done++;
            }
            catch { failed++; }
        }
    }
    Console.WriteLine($"Muestras extraidas {done}, fallidas {failed}");
    return 0;
}
if (args[1] == "dump" && args.Length > 3)
{
    int ok = 0, fail = 0;
    foreach (var a in hits)
    {
        try
        {
            using var data = GameManager.GetAssetData(a);
            if (data is null) { fail++; continue; }
            var path = Path.Combine(args[3], a.TrimStart('/', (char)92).Replace(':', '_'));
            Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            File.WriteAllBytes(path, data.ToArray());
            ok++;
        }
        catch (Exception e) { fail++; if (fail < 5) Console.WriteLine($"{a}: {e.Message}"); }
    }
    Console.WriteLine($"Extraidos {ok}, fallidos {fail}");
    return 0;
}
return 1;
