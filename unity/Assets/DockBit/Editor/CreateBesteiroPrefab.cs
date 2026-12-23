using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace DockBit.PR.Editor {
    public static class CreateBesteiroPrefab {
        [MenuItem("DockBit/Preparar Besteiro (protótipo)")]
        public static void Build(){
            const string modelPath="Assets/DockBit/Models/besteiro/Besteiro.glb";
            const string outDir="Assets/DockBit/Generated";
            AssetDatabase.ImportAsset(modelPath,ImportAssetOptions.ForceSynchronousImport);
            var asset=AssetDatabase.LoadAssetAtPath<GameObject>(modelPath);
            if(!asset)throw new InvalidOperationException("Importar Besteiro.glb através do glTFast antes de gerar o prefab.");
            var clips=AssetDatabase.LoadAllAssetsAtPath(modelPath).OfType<AnimationClip>().ToArray();
            AnimationClip Find(string name){
                var clip=clips.FirstOrDefault(c=>string.Equals(c.name,name,StringComparison.OrdinalIgnoreCase));
                if(!clip)throw new InvalidOperationException("Clip em falta: "+name+"; verificar a importação de animações do glTFast.");
                return clip;
            }
            var root=new GameObject("Besteiro - protótipo");
            try {
                var obj=(GameObject)PrefabUtility.InstantiatePrefab(asset);
                obj.transform.SetParent(root.transform,false);
                // Only one playback system. SampleAnimation drives the imported transforms.
                foreach(var a in obj.GetComponentsInChildren<Animator>(true))a.enabled=false;
                foreach(var a in obj.GetComponentsInChildren<Animation>(true))a.enabled=false;
                var rig=root.AddComponent<BesteiroRig>();rig.model=obj.transform;
                rig.idle=Find("Idle");rig.walk=Find("Walk");rig.run=Find("Run");rig.attack=Find("Attack");
                Directory.CreateDirectory(outDir);AssetDatabase.Refresh();
                var prefab=PrefabUtility.SaveAsPrefabAsset(root,outDir+"/Besteiro.prefab");
                if(!prefab)throw new InvalidOperationException("Não foi possível gerar Besteiro.prefab.");
                AssetDatabase.SaveAssets();Selection.activeObject=prefab;
            } finally { UnityEngine.Object.DestroyImmediate(root); }
        }
    }
}
