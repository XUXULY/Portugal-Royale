using System;
using UnityEngine;

namespace DockBit.PR {
    public sealed class GaloRig : CharacterRig {
        public TextAsset collisionFields, flapGeometry;
        Transform rig, body, head, tail, jaw, wattles, comb;
        readonly Transform[] legs=new Transform[2],feet=new Transform[2],wings=new Transform[2], eyes=new Transform[2],lids=new Transform[2], ends=new Transform[2],toes=new Transform[6];
        readonly SkinnedMeshRenderer[] legsMesh=new SkinnedMeshRenderer[2], lidMesh=new SkinnedMeshRenderer[2];
        readonly Renderer[] eyeRender=new Renderer[2];
        Renderer band; GaloCloth cloth;
        float phase,idlePhase,clock;
        static readonly string[] sides={"Left","Right"};
        static readonly string[] legMorph={"AnkleBack","AnkleForward","Curl","BackCurl","ForwardCurl"};
        void Awake() { Initialize(); }
        public void Initialize() {
            if (rig) return;
            model.localScale=Vector3.one*1.62f;
            rig=Joint("Rig");body=Joint("Body");head=Joint("Head");tail=Joint("Tail");jaw=Joint("Jaw");wattles=Joint("Wattles");comb=Joint("Comb");
            band=RendererAt(Joint("TeamRibbon"));
            for(int i=0;i<2;i++){
                string side=sides[i];
                legs[i]=Joint(side+"Leg");feet[i]=Joint(side+"Foot");wings[i]=Joint(side+"Wing");eyes[i]=Joint(side+"Eye");lids[i]=Joint(side+"Lid");ends[i]=Joint("Ribbon"+side);
                eyeRender[i]=RendererAt(Joint(side+"EyeMesh"));
                legsMesh[i]=RendererAt(Joint(side+"SeamlessLeg")) as SkinnedMeshRenderer;
                lidMesh[i]=RendererAt(Joint(side+"LidMesh")) as SkinnedMeshRenderer;
                if(!legsMesh[i]||!lidMesh[i])throw new InvalidOperationException("Morph targets não importados: "+side);
                for(int k=0;k<3;k++)toes[i*3+k]=Joint(side+"Toe"+k);
            }
            Pose("idle",0);
            cloth=new GaloCloth(this,collisionFields,flapGeometry);
            SetTeam(team);
        }
        public override void SetTeam(int value) {
            team=Mathf.Clamp(value,0,1);
            if(!band)return;
            var color=Hex(team==0?"155bbc":"bb1934");
            SetColor(band,color);cloth?.SetColor(color);
        }
        public override void ResetSecondary() { cloth?.Reset(); }
        public override void Tick(float dt,bool moving,float attackTime,float speedMultiplier) {
            clock+=dt;phase=Mathf.Repeat(phase+dt*2*Mathf.PI/.57f*Mathf.Max(0,speedMultiplier),2*Mathf.PI);
            idlePhase=Mathf.Repeat(idlePhase+dt*2*Mathf.PI/2.4f,2*Mathf.PI);
            if(attackTime<.36f)Pose("attack",attackTime);
            else Pose(moving?"walk":"idle",moving?phase:idlePhase);
            cloth?.Advance(dt);
        }
        public void SetExpressionClock(float value) { clock=value; }
        static void SetMorph(SkinnedMeshRenderer r,string name,float value) {
            int index=r.sharedMesh.GetBlendShapeIndex(name);
            if(index<0)throw new InvalidOperationException("Morph em falta: "+name);
            r.SetBlendShapeWeight(index,value*100f);
        }
        public override void Pose(string state,float t) {
            if(!rig)return;
            bool walk=state=="walk"||state=="run",idle=state=="idle";
            float w=walk||idle?t:0,b=0,f=0;
            if(state=="attack"){
                if(t<.13f)b=1-Mathf.Pow(1-t/.13f,2);
                else if(t<.19f){b=1-(t-.13f)/.06f;f=(t-.13f)/.06f;}
                else if(t<.25f)f=1;
                else if(t<.36f){float q=(t-.25f)/.11f;f=1-q*q*(3-2*q);}
            }
            float stride=walk?Mathf.Sin(w):0,bounce=walk? .018f+.024f*Mathf.Abs(stride):0;
            rig.localPosition=new Vector3(0,bounce/1.62f,0);float breath=Mathf.Sin(clock*2.7f);
            body.localRotation=Rot(.3f*b-.55f*f,0,stride*.045f);
            body.localScale=new Vector3(1+.009f*breath,1+.014f*breath,1+.008f*breath);
            head.localScale=Vector3.one;
            head.localPosition=new Vector3(0,.185f+.006f*breath+.08f*f+.044f*b,-.19f-(walk?Mathf.Sin(w*2)*.025f:0)-.1f*f-.022f*b);
            head.localRotation=Rot(.3f*b-.75f*f+(walk? .035f*Mathf.Sin(w*2):.025f*breath),idle?-Mathf.Sin(w)*.22f:0,-.026f*Mathf.Sin(w));
            tail.localRotation=Rot(-.09f*b+.16f*f+.025f*Mathf.Sin(w*2+.4f),.04f*Mathf.Sin(w),.09f*Mathf.Sin(w));
            float blinkT=Mathf.Repeat(clock,3.65f),blink=blinkT>3.38f?Mathf.Sin(Mathf.Clamp01((blinkT-3.38f)/.24f)*Mathf.PI):0;
            float gaze=Mathf.Sin(clock*1.35f)*.1f;
            jaw.localRotation=Rot(-.42f*f-.1f*b,0,0);
            wattles.localRotation=Rot(.11f*Mathf.Sin(w*2-.7f)+.30f*f-.12f*b,0,.04f*Mathf.Sin(w));
            comb.localRotation=Quaternion.identity;
            for(int i=0;i<2;i++){
                float sign=i==0?-1:1;
                eyes[i].localRotation=Quaternion.identity;lids[i].localRotation=Quaternion.identity;
                var block=new MaterialPropertyBlock();eyeRender[i].GetPropertyBlock(block);
                block.SetVector("_BaseMap_ST",new Vector4(1,1,sign*gaze*.28f+f*.018f,-(.012f*breath-f*.012f)));
                eyeRender[i].SetPropertyBlock(block);
                float close=Mathf.Clamp01(blink+.08f*f);
                SetMorph(lidMesh[i],"HalfBlink",1-Mathf.Abs(close*2-1));
                SetMorph(lidMesh[i],"Blink",Mathf.Max(0,close*2-1));
                wings[i].localRotation=Rot(.03f*Mathf.Sin(w+sign*.5f),.02f*stride*sign,sign*(.017f*breath+.055f*Mathf.Abs(stride)+.12f*f));
                ends[i].localRotation=Quaternion.identity;
                float signum=-sign,a=walk?stride*signum*.64f:-signum*.32f;
                float y=.384f+.339f*(Mathf.Cos(a)-1)-.008f*Mathf.Sin(a);
                if(walk)y=.384f*Mathf.Cos(a)+.072f*Mathf.Sin(a)-bounce/1.62f+.092f*Mathf.Max(0,-Mathf.Cos(w)*signum);
                legs[i].localPosition=Mirror(new Vector3(i==0?-.202f:.202f,y,-.006f));
                legs[i].localRotation=Rot(-a,0,0);
                float ankle=walk?a*.78f:a;
                feet[i].localRotation=Rot(ankle,0,0);
                float curl=walk? .30f*Mathf.Max(0,-Mathf.Cos(w)*signum):0;
                for(int k=0;k<3;k++)toes[i*3+k].localRotation=Rot(-curl*(1-.09f*Mathf.Abs(k-1)),0,0);
                float aa=Mathf.Clamp01(Mathf.Abs(ankle)/.65f),cc=Mathf.Clamp01(curl/.30f);
                bool forward=ankle>=0;
                float[] weights={forward?0:aa*(1-cc),forward?aa*(1-cc):0,(1-aa)*cc,forward?0:aa*cc,forward?aa*cc:0};
                for(int k=0;k<5;k++)SetMorph(legsMesh[i],legMorph[k],weights[k]);
            }
        }
        void OnDestroy(){cloth?.Dispose();}
    }
}
