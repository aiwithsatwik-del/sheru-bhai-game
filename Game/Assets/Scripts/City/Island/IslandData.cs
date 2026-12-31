using System;
using System.IO;
using System.IO.Compression;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>Heights and ground kinds of the big island, from Resources/City/island.bytes (made by Tools/island). Reading is safe on any thread.</summary>
    public static class IslandData
    {
        public const int Magic = 0x314C5349;
        public const float Step = 8;
        public const byte Grass = 0, Dry = 1, Red = 2, Forest = 3, Rock = 4, Sand = 5, Paddy = 6, Town = 7, SeaBed = 8, Concrete = 9, Marsh = 10, Gap = 255;

        [Serializable] public class Lake { public string name; public float x, z, wide, deep, level, depth; }
        [Serializable] public class Site { public string name; public float x, y, z, turn, wide, deep; }
        [Serializable] class Extra { public Lake[] lakes; public Site[] sites; }

        public static bool Ready { get; private set; }
        public static int Nx { get; private set; }
        public static int Nz { get; private set; }
        public static float X0 { get; private set; }
        public static float Z0 { get; private set; }
        public static Lake[] Lakes = Array.Empty<Lake>();
        public static Site[] Sites = Array.Empty<Site>();

        static ushort[] heights;
        static byte[] kinds;

        /// <summary>Call it on the main thread. The second call does nothing.</summary>
        public static void Load()
        {
            if (Ready) return;
            var file = Resources.Load<TextAsset>("City/island");
            if (file == null) { Debug.LogError("ISLAND: Resources/City/island.bytes is missing"); return; }
            using (var zip = new GZipStream(new MemoryStream(file.bytes), CompressionMode.Decompress))
            using (var read = new BinaryReader(zip))
            {
                if (read.ReadInt32() != Magic) { Debug.LogError("ISLAND: island.bytes has the wrong form"); return; }
                int nx = read.ReadInt32(), nz = read.ReadInt32();
                X0 = read.ReadSingle();
                Z0 = read.ReadSingle();
                float step = read.ReadSingle();
                if (Mathf.Abs(step - Step) > .001f) { Debug.LogError("ISLAND: the grid must have steps of 8 m"); return; }
                int n = nx * nz;
                byte[] low = All(read, n), high = All(read, n), kind = All(read, n);
                var h = new ushort[n];
                for (int z = 0, i = 0; z < nz; z++)
                {
                    int last = 0;
                    for (int x = 0; x < nx; x++, i++) h[i] = (ushort)(last = (last + (low[i] | high[i] << 8)) & 0xFFFF);
                }
                (Nx, Nz, heights, kinds) = (nx, nz, h, kind);
            }
            Resources.UnloadAsset(file);
            var json = Resources.Load<TextAsset>("City/world");
            if (json != null)
            {
                var extra = JsonUtility.FromJson<Extra>(json.text);
                Lakes = extra.lakes ?? Array.Empty<Lake>();
                Sites = extra.sites ?? Array.Empty<Site>();
            }
            Ready = true;
        }

        // A zip stream may give less than was asked for
        static byte[] All(BinaryReader read, int n)
        {
            var a = new byte[n];
            for (int at = 0; at < n;)
            {
                int got = read.Read(a, at, n - at);
                if (got <= 0) throw new EndOfStreamException("island.bytes is too short");
                at += got;
            }
            return a;
        }

        /// <summary>The height of a grid point. Outside the world it is the one at the edge.</summary>
        public static float At(int ix, int iz) => heights[Mathf.Clamp(iz, 0, Nz - 1) * Nx + Mathf.Clamp(ix, 0, Nx - 1)] * .02f - 64;
        public static byte KindAt(int ix, int iz) => kinds[Mathf.Clamp(iz, 0, Nz - 1) * Nx + Mathf.Clamp(ix, 0, Nx - 1)];

        /// <summary>The square from this grid point to the next one is part of the first city.</summary>
        public static bool HoleAt(int ix, int iz) =>
            KindAt(ix, iz) == Gap && KindAt(ix + 1, iz) == Gap && KindAt(ix, iz + 1) == Gap && KindAt(ix + 1, iz + 1) == Gap;

        /// <summary>The ground as the near land shows it: every square is cut from its (0, 0) corner to its (1, 1) corner.</summary>
        public static float Height(float x, float z)
        {
            if (!Ready) return 0;
            float u = (x - X0) / Step, v = (z - Z0) / Step;
            int ix = Mathf.FloorToInt(u), iz = Mathf.FloorToInt(v);
            u -= ix;
            v -= iz;
            float a = At(ix, iz), c = At(ix + 1, iz + 1);
            return u > v ? a + (At(ix + 1, iz) - a) * u + (c - At(ix + 1, iz)) * v
                         : a + (At(ix, iz + 1) - a) * v + (c - At(ix, iz + 1)) * u;
        }

        public static byte Kind(float x, float z) => Ready ? KindAt(Mathf.RoundToInt((x - X0) / Step), Mathf.RoundToInt((z - Z0) / Step)) : (byte)0;
        public static bool Hole(float x, float z) => Ready && HoleAt(Mathf.FloorToInt((x - X0) / Step), Mathf.FloorToInt((z - Z0) / Step));

        public static Vector3 NormalAt(int ix, int iz) =>
            new Vector3(At(ix - 1, iz) - At(ix + 1, iz), 2 * Step, At(ix, iz - 1) - At(ix, iz + 1)).normalized;

        /// <summary>Softened over 8 m to each side.</summary>
        public static Vector3 Normal(float x, float z) =>
            new Vector3(Height(x - Step, z) - Height(x + Step, z), 2 * Step, Height(x, z - Step) - Height(x, z + Step)).normalized;
    }
}
