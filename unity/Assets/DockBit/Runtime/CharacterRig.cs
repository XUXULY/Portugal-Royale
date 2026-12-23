using System;
using System.IO;
using System.IO.Compression;
using System.Text;
using UnityEngine;

namespace DockBit.PR {
    public abstract class CharacterRig : MonoBehaviour {
        public Transform model;
        public int team;
        public abstract void Pose(string state, float time);
        public abstract void Tick(float dt, bool moving, float attackTime, float speedMultiplier);
        public abstract void SetTeam(int value);
        public abstract void ResetSecondary();
        public void FaceDirection(Vector3 direction, float dt, bool snap = false) {
            if (new Vector2(direction.x,direction.z).sqrMagnitude < 0.000001f) return;
            var target = Quaternion.LookRotation(-new Vector3(direction.x,0,direction.z),Vector3.up);
            transform.rotation = snap ? target : Quaternion.Slerp(transform.rotation,target,Mathf.Clamp01(dt*14));
        }
        public Transform Joint(string n) {
            foreach (Transform t in model.GetComponentsInChildren<Transform>(true))
                if (t.name == n) return t;
            throw new InvalidOperationException("Articulação aprovada em falta: "+n);
        }
        internal static Vector3 Mirror(Vector3 v) => new Vector3(-v.x,v.y,v.z);
        internal static Quaternion Rot(float x,float y,float z) =>
            Quaternion.Euler(x*Mathf.Rad2Deg,-y*Mathf.Rad2Deg,-z*Mathf.Rad2Deg);
        internal static Color Hex(string hex) {
            if (!ColorUtility.TryParseHtmlString("#"+hex,out Color color)) throw new ArgumentException(hex);
            return color;
        }
        internal static Renderer RendererAt(Transform t) {
            var r=t.GetComponent<Renderer>();
            if (!r) r=t.GetComponentInChildren<Renderer>(true);
            if (!r) throw new InvalidOperationException("Malha em falta: "+t.name);
            return r;
        }
        internal static BinaryReader Read(TextAsset data,string magic) {
            if (!data) throw new InvalidOperationException("Dados aprovados em falta: "+magic);
            var zipped=new MemoryStream(data.bytes);
            using var gzip=new GZipStream(zipped,CompressionMode.Decompress);
            var raw=new MemoryStream(); gzip.CopyTo(raw); raw.Position=0;
            var reader=new BinaryReader(raw);
            if (Encoding.ASCII.GetString(reader.ReadBytes(4))!=magic) throw new InvalidDataException(magic);
            return reader;
        }
        internal static string Name(BinaryReader r) => Encoding.UTF8.GetString(r.ReadBytes(r.ReadInt32()));
        internal static Vector3 V(BinaryReader r) => new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
        internal static void SetColor(Renderer r,Color color) {
            var block=new MaterialPropertyBlock();r.GetPropertyBlock(block);
            block.SetColor("_BaseColor",color);r.SetPropertyBlock(block);
        }
    }
}
