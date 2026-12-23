using UnityEngine;
namespace DockBit.PR {
    public sealed class CharacterLab : MonoBehaviour {
        public CharacterRig galoPrefab,caretoPrefab;
        public Camera cameraView;
        CharacterRig current;
        bool careto,red,spin,paused;
        int mode;
        float attackTime=10,yaw=30,clock;
        string smokeResult="";
        string[] labels={"Repouso","Caminhada","Corrida","Ataque"};
        void Start(){Show(false);}
        void Show(bool selectCareto){
            if(current)Destroy(current.gameObject);
            careto=selectCareto;current=Instantiate(careto?caretoPrefab:galoPrefab);
            current.SetTeam(red?1:0);current.transform.rotation=Quaternion.Euler(0,yaw,0);
            current.ResetSecondary();attackTime=10;mode=0;
        }
        void Update(){
            if(!current||paused)return;
            float dt=Mathf.Min(Time.deltaTime,.05f);clock+=dt;
            if(spin)yaw+=dt*35;
            current.transform.rotation=Quaternion.Euler(0,yaw,0);
            if(mode==3){attackTime+=dt;if(attackTime>=1)attackTime=0;}else attackTime=10;
            current.Tick(dt,mode==1||mode==2,attackTime,careto&&mode==1? .5f:1f);
        }
        void RunSmokeTest(){
            CharacterRig a=null,b=null;
            try {
                a=Instantiate(galoPrefab,new Vector3(20,0,0),Quaternion.identity);
                b=Instantiate(caretoPrefab,new Vector3(23,0,0),Quaternion.identity);
                foreach(var test in new[]{a,b}) {
                    for(int side=0;side<2;side++) {
                        test.SetTeam(side);test.ResetSecondary();
                        for(int i=0;i<60;i++){
                            test.transform.rotation=Quaternion.Euler(0,i*6,0);
                            test.Tick(1f/60,i<30,i>=30?(i-30)/60f:10,1);
                            foreach(var tr in test.model.GetComponentsInChildren<Transform>()){
                                var pos=tr.position;
                                if(float.IsNaN(pos.x)||float.IsNaN(pos.y)||float.IsNaN(pos.z)||float.IsInfinity(pos.x)||float.IsInfinity(pos.y)||float.IsInfinity(pos.z))
                                    throw new System.InvalidOperationException("Transform inválido: "+tr.name);
                            }
                        }
                    }
                }
                smokeResult="Teste de execução: OK";
                Debug.Log("DockBit smoke test: ambas as equipas, marcha, ataque, rotação e física executaram sem transforms inválidos.");
            } catch(System.Exception ex) {smokeResult="Teste de execução: FALHOU";Debug.LogException(ex);}
            finally{if(a)Destroy(a.gameObject);if(b)Destroy(b.gameObject);}
        }
        void OnGUI(){
            if(!current)return;
            // Small-screen friendly scroll-free control layout, for testing only.
            float scale=Mathf.Clamp(Screen.width/1000f,.65f,1.3f);
            GUI.matrix=Matrix4x4.TRS(Vector3.zero,Quaternion.identity,Vector3.one*scale);
            GUILayout.BeginArea(new Rect(12,12,270,500),GUI.skin.box);
            GUILayout.Label("DockBit Games — Portugal Royale");
            GUILayout.Label("Modelos aprovados · teste Unity");
            GUILayout.BeginHorizontal();if(GUILayout.Button("Galo",GUILayout.Height(32)))Show(false);if(GUILayout.Button("Careto",GUILayout.Height(32)))Show(true);GUILayout.EndHorizontal();
            GUILayout.BeginHorizontal();
            if(GUILayout.Button("Azul")){red=false;current.SetTeam(0);}if(GUILayout.Button("Vermelha")){red=true;current.SetTeam(1);}GUILayout.EndHorizontal();
            int next=GUILayout.SelectionGrid(mode,labels,2);
            if(next!=mode){mode=next;attackTime=mode==3?0:10;}
            GUILayout.Label("Orientação: "+Mathf.RoundToInt(Mathf.Repeat(yaw,360))+"°");
            yaw=GUILayout.HorizontalSlider(Mathf.Repeat(yaw,360),0,360);
            spin=GUILayout.Toggle(spin,"Rotação automática");
            paused=GUILayout.Toggle(paused,"Pausar");
            if(GUILayout.Button("Repor física"))current.ResetSecondary();
            if(GUILayout.Button("Validar personagens"))RunSmokeTest();
            GUILayout.Label(smokeResult);
            GUILayout.Label("FPS: "+Mathf.RoundToInt(1/Mathf.Max(.001f,Time.unscaledDeltaTime)));
            GUILayout.EndArea();
            if(paused)current.transform.rotation=Quaternion.Euler(0,yaw,0);
        }
    }
}
