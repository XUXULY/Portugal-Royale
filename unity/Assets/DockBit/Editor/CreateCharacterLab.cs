using System;
using System.IO;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace DockBit.PR.Editor {
    public static class CreateCharacterLab {
        const string Base="Assets/DockBit/";
        const string Generated=Base+"Generated/";
        const string Models=Base+"Models/";
        [Serializable] class MaterialTable { public NodeMaterial[] nodes; }
        [Serializable] class NodeMaterial { public string node,material;public float[] color;public float metal,rough;public bool doubleSided; }
        static Color ColorHex(string v){ColorUtility.TryParseHtmlString("#"+v,out Color c);return c;}
        static Texture2D TextureAt(string path,bool normal=false,bool clamp=false){
            var importer=AssetImporter.GetAtPath(path) as TextureImporter;
            if(importer!=null){
                var type=normal?TextureImporterType.NormalMap:TextureImporterType.Default;
                var wrap=clamp?TextureWrapMode.Clamp:TextureWrapMode.Repeat;
                if(importer.textureType!=type||importer.wrapMode!=wrap||importer.anisoLevel!=4||importer.maxTextureSize!=4096){
                    importer.textureType=type;importer.wrapMode=wrap;importer.anisoLevel=4;importer.maxTextureSize=4096;importer.SaveAndReimport();
                }
            }
            return Load<Texture2D>(path);
        }
        static T Load<T>(string path) where T:UnityEngine.Object {
            var a=AssetDatabase.LoadAssetAtPath<T>(path);if(!a)throw new InvalidOperationException("Asset em falta: "+path);return a;
        }
        static T Save<T>(T asset,string name) where T:UnityEngine.Object{
            string path=Generated+name;var old=AssetDatabase.LoadAssetAtPath<T>(path);
            if(old){EditorUtility.CopySerialized(asset,old);UnityEngine.Object.DestroyImmediate(asset);EditorUtility.SetDirty(old);return old;}
            AssetDatabase.CreateAsset(asset,path);return asset;
        }
        static Transform Find(Transform root,string n){
            foreach(var t in root.GetComponentsInChildren<Transform>(true))if(t.name==n)return t;
            throw new InvalidOperationException("Nó importado em falta: "+n);
        }
        static Renderer RendererAt(Transform t){
            var r=t.GetComponent<Renderer>();if(!r)r=t.GetComponentInChildren<Renderer>(true);if(!r)throw new InvalidOperationException("Mesh em falta: "+t.name);return r;
        }
        static Material Lit(string name,Color color,float rough,float metal,Texture2D texture=null,Texture2D normal=null,bool twoSided=false,float normalScale=.62f, bool specularWorkflow=false){
            var shader=Shader.Find("Universal Render Pipeline/Lit");if(!shader)throw new InvalidOperationException("URP Lit em falta");
            var m=new Material(shader){name=name};m.SetColor("_BaseColor",color);m.SetFloat("_Smoothness",1-rough);m.SetFloat("_Metallic",metal);
            if(texture)m.SetTexture("_BaseMap",texture);
            if(normal){m.SetTexture("_BumpMap",normal);m.SetFloat("_BumpScale",normalScale);m.EnableKeyword("_NORMALMAP");}
            if(twoSided)m.SetFloat("_Cull",0);
            if(specularWorkflow){m.SetFloat("_WorkflowMode",0);m.SetColor("_SpecColor",new Color(.08f,.08f,.08f));m.EnableKeyword("_SPECULAR_SETUP");}
            return Save(m,name+".mat");
        }
        static void SetURP(){
            Directory.CreateDirectory(Generated);AssetDatabase.Refresh();
            var renderer=AssetDatabase.LoadAssetAtPath<UniversalRendererData>(Generated+"Renderer.asset");
            if(!renderer){renderer=ScriptableObject.CreateInstance<UniversalRendererData>();AssetDatabase.CreateAsset(renderer,Generated+"Renderer.asset");}
            var pipeline=AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(Generated+"PortugalRoyaleURP.asset");
            if(!pipeline){pipeline=UniversalRenderPipelineAsset.Create(renderer);AssetDatabase.CreateAsset(pipeline,Generated+"PortugalRoyaleURP.asset");}
            GraphicsSettings.defaultRenderPipeline=pipeline;QualitySettings.renderPipeline=pipeline;
            PlayerSettings.colorSpace=ColorSpace.Linear;PlayerSettings.companyName="DockBit Games";PlayerSettings.productName="Portugal Royale";
            PlayerSettings.defaultScreenWidth=1280;PlayerSettings.defaultScreenHeight=800;
            AssetDatabase.SaveAssets();
        }
        static GameObject Model(string kind,string file,Transform root){
            string path=Models+kind+"/"+file;
            AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
            var prefab=Load<GameObject>(path);
            var obj=(GameObject)PrefabUtility.InstantiatePrefab(prefab);
            obj.transform.SetParent(root,false);
            // The archive uses a -Z forward axis. glTFast mirrors X on import.
            obj.transform.localPosition=Vector3.zero;obj.transform.localRotation=Quaternion.identity;obj.transform.localScale=Vector3.one;
            return obj;
        }
        static GaloRig MakeGalo(){
            var root=new GameObject("Galo de Barcelos");
            var rig=root.AddComponent<GaloRig>();
            rig.model=Model("galo-360","galo-360.gltf",root.transform).transform;
            var path=Models+"galo-360/";
            var cloth=Lit("DBGaloScarf",ColorHex("155bbc"),.97f,0,TextureAt(path+"texture-05.png"),TextureAt(path+"texture-04.png",true),true,.60f,true);
            foreach(string n in new[]{"TeamRibbon","RibbonLeftCloth","RibbonRightCloth"})RendererAt(Find(rig.model,n)).sharedMaterial=cloth;
            var eye=Lit("DBGaloEye",Color.white,.28f,0,TextureAt(path+"texture-03.png",false,true));
            foreach(string n in new[]{"LeftEyeMesh","RightEyeMesh"})RendererAt(Find(rig.model,n)).sharedMaterial=eye;
            // The rest of the glazed porcelain retains its glTF PBR textures and clearcoat.
            rig.collisionFields=Load<TextAsset>(Base+"Data/galo-fields.bytes");rig.flapGeometry=Load<TextAsset>(Base+"Data/galo-flaps.bytes");
            return rig;
        }
        static CaretoRig MakeCareto(){
            var root=new GameObject("Careto de Podence");
            var rig=root.AddComponent<CaretoRig>();
            rig.model=Model("careto","careto.gltf",root.transform).transform;
            rig.motion=Load<TextAsset>(Base+"Data/careto-motion.bytes");
            var table=JsonUtility.FromJson<MaterialTable>(Load<TextAsset>(Base+"Data/careto-materials.json").text);
            string p=Models+"careto/";
            var cache=new Dictionary<string,Material>();
            foreach(var entry in table.nodes){
                string material=entry.material;
                bool bandTip=entry.node.StartsWith("BandTip_");
                bool fringe=entry.node.StartsWith("Fringe_")||bandTip;
                bool team=material=="CaretoTeamWool"||material=="CaretoTeamBand"||bandTip;
                bool mask=material=="CaretoTeamMask";
                string id=(mask?"DBMask":team?"DBTeam":"DB")+material+(fringe?(bandTip?"BandFringe":"Fringe"):"");
                if(!cache.TryGetValue(id,out var m)){
                    var color=new Color(entry.color[0],entry.color[1],entry.color[2],entry.color[3]).gamma;
                    if(team)color=ColorHex("164dcf");else if(mask)color=ColorHex("1753bc");
                    float rough=entry.rough,metal=entry.metal;string maps=null;bool doubleSided=entry.doubleSided;
                    switch(material){
                        case "CaretoTeamMask":maps="tin";rough=.42f;metal=.23f;break;
                        case "CaretoTeamWool":case "CaretoGoldenWool":case "CaretoGreenWool":maps="wool";rough=.94f;break;
                        case "CaretoTeamBand":case "CaretoDarkCloth":maps="band";rough=.93f;doubleSided=true;break;
                        case "CaretoLeather":case "CaretoDarkLeather":case "CaretoBootSole":maps="leather";rough=.73f;break;
                        case "CaretoBellBrass":case "CaretoBellInner":maps="tin";rough=.43f;metal=.68f;doubleSided=true;break;
                        case "CaretoWood":case "CaretoStaffRed":case "CaretoStaffYellow":maps="wood";rough=.68f;break;
                    }
                    if(fringe){
                        if(!team)color=ColorHex(material=="CaretoGoldenWool"?"dfa624":"285e39");
                        maps=bandTip?"band":"wool";
                        var shader=Shader.Find("DockBit/Fringe");if(!shader)throw new InvalidOperationException("Shader de franjas em falta");
                        m=new Material(shader){name=id};m.SetColor("_BaseColor",color);m.SetTexture("_BaseMap",TextureAt(p+maps+"-color.png"));
                        m.SetTexture("_BumpMap",TextureAt(p+maps+"-normal.png",true));m.SetFloat("_BumpScale",.55f);
                        m=Save(m,id+".mat");
                    } else m=Lit(id,color,rough,metal,maps==null?null:TextureAt(p+maps+"-color.png"),maps==null?null:TextureAt(p+maps+"-normal.png",true),doubleSided);
                    cache.Add(id,m);
                }
                RendererAt(Find(rig.model,entry.node)).sharedMaterial=m;
            }
            return rig;
        }
        static void ValidateMorphs(GaloRig rig){
            foreach(var side in new[]{"Left","Right"}){
                foreach(var name in new[]{side+"SeamlessLeg",side+"LidMesh"}){
                    var sr=RendererAt(Find(rig.model,name)) as SkinnedMeshRenderer;
                    int count=name.EndsWith("LidMesh")?2:5;
                    if(!sr||sr.sharedMesh.blendShapeCount!=count)throw new InvalidOperationException("Morph targets: "+name);
                }
            }
        }
        static CharacterRig SavePrefab(CharacterRig rig,string name){
            var asset=PrefabUtility.SaveAsPrefabAsset(rig.gameObject,Generated+name+".prefab");
            UnityEngine.Object.DestroyImmediate(rig.gameObject);
            if(!asset)throw new InvalidOperationException(name);return asset.GetComponent<CharacterRig>();
        }
        [MenuItem("DockBit/Preparar laboratório aprovado")]
        public static void Build(){
            if(EditorApplication.isPlaying)throw new InvalidOperationException("Parar Play Mode antes de preparar.");
            if(!Application.isBatchMode&&!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
            SetURP();
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var g=MakeGalo();ValidateMorphs(g);var galo=SavePrefab(g,"Galo");
            var careto=SavePrefab(MakeCareto(),"Careto");
            var stage=new GameObject("Character Laboratory");var lab=stage.AddComponent<CharacterLab>();lab.galoPrefab=galo;lab.caretoPrefab=careto;
            var cam=new GameObject("Camera").AddComponent<Camera>();cam.tag="MainCamera";cam.orthographic=true;cam.orthographicSize=1.73f;cam.backgroundColor=ColorHex("304c5d");cam.clearFlags=CameraClearFlags.SolidColor;
            cam.transform.position=new Vector3(3.2f,2.1f,-5.5f);cam.transform.LookAt(new Vector3(0,1.15f,0));lab.cameraView=cam;
            var platform=GameObject.CreatePrimitive(PrimitiveType.Cylinder);platform.name="Base de teste";platform.transform.position=new Vector3(0,-.055f,0);platform.transform.localScale=new Vector3(2.8f,.05f,2.8f);platform.GetComponent<Renderer>().sharedMaterial=Lit("DBPlatform",ColorHex("68818b"),.81f,0);
            LightAt("Luz principal",new Vector3(48,-25,0),ColorHex("fff1db"),1.25f,true);
            LightAt("Preenchimento",new Vector3(24,115,0),ColorHex("d0e3ff"),.55f,false);
            LightAt("Contraluz",new Vector3(40,175,0),Color.white,.7f,false);
            RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=ColorHex("9aafca");
            var sky=new Material(Shader.Find("Skybox/Panoramic")){name="DBStudioSky"};sky.SetTexture("_MainTex",Load<Texture2D>(Models+"galo-studio.hdr"));
            RenderSettings.skybox=Save(sky,"DBStudioSky.mat");RenderSettings.defaultReflectionMode=DefaultReflectionMode.Skybox;RenderSettings.reflectionIntensity=1;
            DynamicGI.UpdateEnvironment();
            string scenePath=Generated+"CharacterLab.unity";EditorSceneManager.SaveScene(scene,scenePath);
            EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(scenePath,true)};
            AssetDatabase.SaveAssets();
            Debug.Log("DockBit: modelos importados e laboratório preparado. Executar Play para validação visual.");
        }
        static void LightAt(string name,Vector3 euler,Color color,float intensity,bool shadow){
            var light=new GameObject(name).AddComponent<Light>();light.type=LightType.Directional;light.transform.rotation=Quaternion.Euler(euler);light.color=color;light.intensity=intensity;light.shadows=shadow?LightShadows.Soft:LightShadows.None;
        }
    }
}
