using System;
using System.Collections.Generic;
using UnityEngine;

namespace DockBit.PR {
    public sealed class CaretoRig : CharacterRig {
        public TextAsset motion;
        public const int HitPoints=255, Damage=80, CardCost=3, Quantity=3;
        public const float Speed=2.3f, WalkSpeed=1.15f, AttackDuration=.80f, AttackContact=.36f, AttackInterval=1f, Reach=.4f;
        class Clip { public float duration; public int frames; public float[] data; }
        class Flex { public Renderer renderer; public bool team,band; public Vector3 prev,velocity,bend,bendVelocity; public MaterialPropertyBlock block=new(); }
        class Pendulum { public Transform node; public Vector3 prev,velocity; public Vector2 angle,angularVelocity; public float limit; }
        readonly Dictionary<string,Clip> clips=new();
        readonly List<Flex> flexible=new();readonly List<Pendulum> pendulums=new();
        readonly List<Renderer> mask=new(),teamParts=new();
        Transform[] joints;
        float phase,idlePhase;
        void Awake(){Initialize();}
        public void Initialize(){
            if(joints!=null)return;
            model.localScale=Vector3.one*.94f;
            using var r=Read(motion,"DBM1");
            joints=new Transform[r.ReadInt32()];
            for(int i=0;i<joints.Length;i++)joints[i]=Joint(Name(r));
            int count=r.ReadInt32();
            for(int i=0;i<count;i++){
                string name=Name(r);var c=new Clip{duration=r.ReadSingle(),frames=r.ReadInt32()};
                c.data=new float[c.frames*joints.Length*10];
                for(int j=0;j<c.data.Length;j++)c.data[j]=r.ReadSingle();clips.Add(name,c);
            }
            foreach(var renderer in model.GetComponentsInChildren<Renderer>(true)){
                var m=renderer.sharedMaterial;if(!m)continue;
                string id=m.name;
                if(id.StartsWith("DBMask"))mask.Add(renderer);
                if(id.StartsWith("DBTeam"))teamParts.Add(renderer);
                if(id.Contains("Fringe"))flexible.Add(new Flex{renderer=renderer,team=id.StartsWith("DBTeam"),band=id.Contains("Band")});
            }
            for(int i=0;i<4;i++){AddPendulum("Bell"+i,.42f);AddPendulum("Clapper"+i,.32f);}
            AddPendulum("HatTassel",.32f);
            Pose("idle",0);SetTeam(team);ResetSecondary();
        }
        void AddPendulum(string name,float limit){pendulums.Add(new Pendulum{node=Joint(name),limit=limit});}
        public override void SetTeam(int value){
            team=Mathf.Clamp(value,0,1);
            foreach(var r in mask)SetColor(r,Hex(team==0?"1753bc":"b92b23"));
            foreach(var r in teamParts)SetColor(r,Hex(team==0?"164dcf":"c62525"));
        }
        public override void Pose(string state,float t){
            if(joints==null)return;
            var c=clips[state];
            float u=(state=="idle"||state=="walk"||state=="run")?Mathf.Repeat(t/(2*Mathf.PI),1):Mathf.Clamp01(t/c.duration);
            float f=u*(c.frames-1);int i=Mathf.Min((int)f,c.frames-2);float w=f-i;
            for(int n=0;n<joints.Length;n++){
                int a=(i*joints.Length+n)*10,b=a+joints.Length*10;
                var d=c.data;var j=joints[n];
                j.localPosition=Vector3.Lerp(new Vector3(d[a],d[a+1],d[a+2]),new Vector3(d[b],d[b+1],d[b+2]),w);
                j.localRotation=Quaternion.Slerp(new Quaternion(d[a+3],d[a+4],d[a+5],d[a+6]),new Quaternion(d[b+3],d[b+4],d[b+5],d[b+6]),w);
                j.localScale=Vector3.Lerp(new Vector3(d[a+7],d[a+8],d[a+9]),new Vector3(d[b+7],d[b+8],d[b+9]),w);
            }
        }
        public override void Tick(float dt,bool moving,float attackTime,float speedMultiplier){
            float speed=Speed*Mathf.Max(0,speedMultiplier);bool running=speed>WalkSpeed*1.35f;string profile=running?"run":"walk";
            if(moving)phase=Mathf.Repeat(phase+dt*2*Mathf.PI/clips[profile].duration*speed/(running?Speed:WalkSpeed),2*Mathf.PI);
            idlePhase=Mathf.Repeat(idlePhase+dt*Mathf.PI,2*Mathf.PI);
            if(attackTime<AttackDuration)Pose("attack",attackTime);else if(moving&&speed>.001f)Pose(profile,phase);else Pose("idle",idlePhase);
            AdvancePhysics(dt);
        }
        public override void ResetSecondary(){
            foreach(var f in flexible){f.prev=f.renderer.transform.TransformPoint(new Vector3(0,-.09f,.04f));f.velocity=f.bend=f.bendVelocity=Vector3.zero;SetBend(f);}
            foreach(var p in pendulums){p.prev=p.node.position;p.velocity=Vector3.zero;p.angle=p.angularVelocity=Vector2.zero;p.node.localRotation=Quaternion.identity;}
        }
        void SetBend(Flex f){f.renderer.GetPropertyBlock(f.block);f.block.SetVector("_Bend",f.bend);f.renderer.SetPropertyBlock(f.block);}
        void AdvancePhysics(float delta){
            if(delta<=0)return;float dt=Mathf.Min(delta,.035f);
            foreach(var f in flexible){
                var node=f.renderer.transform;var current=node.TransformPoint(new Vector3(0,-.09f,.04f));
                if(Vector3.Distance(current,f.prev)>.5f){f.prev=current;f.velocity=f.bend=f.bendVelocity=Vector3.zero;SetBend(f);continue;}
                var vel=(current-f.prev)/dt;var acc=Vector3.ClampMagnitude((vel-f.velocity)/dt,30);
                var local=node.worldToLocalMatrix.MultiplyVector(-acc*.0009f+new Vector3(0,-.0045f,0));
                var goal=Vector3.ClampMagnitude(local,f.band? .034f:.021f);
                f.bendVelocity+=(goal-f.bend)*135*dt;f.bendVelocity*=Mathf.Exp(-11*dt);
                f.bend=Vector3.ClampMagnitude(f.bend+f.bendVelocity*dt,f.band? .037f:.025f);f.prev=current;f.velocity=vel;SetBend(f);
            }
            foreach(var p in pendulums){
                var current=p.node.position;
                if(Vector3.Distance(current,p.prev)>.5f){p.prev=current;p.velocity=Vector3.zero;p.angle=p.angularVelocity=Vector2.zero;p.node.localRotation=Quaternion.identity;continue;}
                var vel=(current-p.prev)/dt;var acc=Vector3.ClampMagnitude((vel-p.velocity)/dt,24);
                var local=Mirror(p.node.parent.worldToLocalMatrix.MultiplyVector(new Vector3(0,-9.8f,0)-acc));
                var goal=Vector2.ClampMagnitude(new Vector2(Mathf.Atan2(-local.z,Mathf.Max(1,-local.y)),Mathf.Atan2(local.x,Mathf.Max(1,-local.y))),p.limit);
                p.angularVelocity+=(goal-p.angle)*82*dt;p.angularVelocity*=Mathf.Exp(-6.8f*dt);p.angle=Vector2.ClampMagnitude(p.angle+p.angularVelocity*dt,p.limit);
                p.node.localRotation=Rot(p.angle.x,0,p.angle.y);p.prev=current;p.velocity=vel;
            }
        }
    }
}
