using System;
using System.Collections.Generic;
using UnityEngine;

namespace DockBit.PR {
    // Character prototype: articulated glTF node animations, not humanoid retargeting.
    // Configure the imported GLB and its four clips with the editor menu.
    public sealed class BesteiroRig : CharacterRig {
        public AnimationClip idle, walk, run, attack;
        struct Rest {
            public Transform t;
            public Vector3 p,s;
            public Quaternion q;
            public Rest(Transform t) { this.t=t;p=t.localPosition;q=t.localRotation;s=t.localScale; }
            public void Restore(){t.localPosition=p;t.localRotation=q;t.localScale=s;}
        }
        Rest[] rest;
        float clock;
        string previous;
        void EnsureRest(){
            if(rest!=null)return;
            if(!model)throw new InvalidOperationException("Besteiro: modelo em falta.");
            var list=new List<Rest>();
            foreach(var t in model.GetComponentsInChildren<Transform>(true))list.Add(new Rest(t));
            rest=list.ToArray();
        }
        public override void ResetSecondary(){EnsureRest();foreach(var r in rest)r.Restore();clock=0;previous=null;}
        public override void SetTeam(int v){
            team=v;
            if(!model)return;
            Color c=Hex(v==0?"204d9c":"a62c31");
            foreach(var r in model.GetComponentsInChildren<Renderer>(true)){
                var mats=r.sharedMaterials;
                for(int i=0;i<mats.Length;i++){
                    var mat=mats[i];
                    if(!mat||!mat.name.StartsWith("BesteiroTeamTextile",StringComparison.Ordinal))continue;
                    var block=new MaterialPropertyBlock();r.GetPropertyBlock(block,i);
                    foreach(var property in new[]{"_BaseColor","_Color","baseColorFactor","_BaseColorFactor"})
                        if(mat.HasProperty(property))block.SetColor(property,c);
                    r.SetPropertyBlock(block,i);
                }
            }
        }
        public override void Pose(string state,float time){
            EnsureRest();
            foreach(var r in rest)r.Restore(); // clips deliberately omit channels that remain at rest
            AnimationClip clip=state=="attack"?attack:state=="run"?run:state=="walk"?walk:idle;
            if(!clip)return;
            float sample=state=="attack"?Mathf.Clamp(time,0,clip.length):Mathf.Repeat(time,Mathf.Max(.001f,clip.length));
            clip.SampleAnimation(model.gameObject,sample);
        }
        public override void Tick(float dt,bool moving,float attackTime,float speedMultiplier){
            string state=attackTime>=0&&attackTime<1.3f?"attack":moving?(speedMultiplier>=.8f?"run":"walk"):"idle";
            if(previous!=state){clock=0;previous=state;}else clock+=Mathf.Max(0,dt);
            Pose(state,state=="attack"?attackTime:clock);
        }
    }
}
