using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace DockBit.PR {
    // Port of the approved 90-particle XPBD cloth. The original triangulation,
    // thickness, UVs and weights were exported directly from the Godot model.
    internal sealed class GaloCloth {
        const int NX=5, NY=9, Count=45, Pins=5;
        const float DT=1f/60, Contact=.013f, Separation=.0038f;
        readonly Flap[] flaps;
        readonly Field[] fields;
        float accumulator;
        sealed class Field {
            readonly Transform node;
            readonly Vector3 origin;
            readonly Vector3Int dims;
            readonly float step,quant;
            readonly short[] data;
            Matrix4x4 forward,inverse;
            Vector3 prevPos,curPos,prevScale,curScale;
            Quaternion prevRot,curRot;
            float scale;
            public Field(GaloRig rig,BinaryReader r){
                node=rig.Joint(CharacterRig.Name(r));origin=CharacterRig.V(r);
                dims=new Vector3Int(r.ReadInt32(),r.ReadInt32(),r.ReadInt32());
                step=r.ReadSingle();quant=r.ReadSingle();
                int bytes=r.ReadInt32();if(bytes!=dims.x*dims.y*dims.z*2)throw new InvalidDataException("SDF");
                data=new short[bytes/2];for(int i=0;i<data.Length;i++)data[i]=r.ReadInt16();Reset();
            }
            public void Reset(){Begin();Finish();Update(1);}
            public void Begin(){curPos=node.position;curRot=node.rotation;curScale=node.lossyScale;}
            public void Finish(){prevPos=curPos;prevRot=curRot;prevScale=curScale;}
            public void Update(float t){
                var s=Vector3.Lerp(prevScale,curScale,t);
                forward=Matrix4x4.TRS(Vector3.Lerp(prevPos,curPos,t),Quaternion.Slerp(prevRot,curRot,t),s);
                inverse=forward.inverse;scale=Mathf.Max(.0001f,Mathf.Abs(s.x));
            }
            float Distance(Vector3 p){
                var v=(p-origin)/step;
                if(v.x<0||v.y<0||v.z<0||v.x>=dims.x-1||v.y>=dims.y-1||v.z>=dims.z-1)return 1;
                int x=(int)v.x,y=(int)v.y,z=(int)v.z;
                var f=v-new Vector3(x,y,z);int n=x+dims.x*(y+dims.y*z),stride=dims.x*dims.y;
                float a=Mathf.Lerp(data[n],data[n+1],f.x),b=Mathf.Lerp(data[n+dims.x],data[n+dims.x+1],f.x);
                float c=Mathf.Lerp(data[n+stride],data[n+stride+1],f.x),d=Mathf.Lerp(data[n+stride+dims.x],data[n+stride+dims.x+1],f.x);
                return Mathf.Lerp(Mathf.Lerp(a,b,f.y),Mathf.Lerp(c,d,f.y),f.z)*quant;
            }
            public Vector3 Project(Vector3 world,float margin){
                var p=CharacterRig.Mirror(inverse.MultiplyPoint3x4(world));
                float localMargin=margin/scale,d=Distance(p);
                if(d>=localMargin)return world;
                float e=step*.55f;
                var n=new Vector3(Distance(p+Vector3.right*e)-Distance(p-Vector3.right*e),Distance(p+Vector3.up*e)-Distance(p-Vector3.up*e),Distance(p+Vector3.forward*e)-Distance(p-Vector3.forward*e)).normalized;
                if(n.sqrMagnitude<.5f)return world;
                return forward.MultiplyPoint3x4(CharacterRig.Mirror(p+n*(localMargin-d)));
            }
        }
        sealed class Flap {
            public readonly Vector3[] rest=new Vector3[Count],positions=new Vector3[Count],previous=new Vector3[Count],pinPrevious=new Vector3[Pins];
            readonly Vector3[] local=new Vector3[Count];
            readonly Quaternion[] restFrames=new Quaternion[Count];
            readonly Transform[] bones=new Transform[Count];
            readonly float[] tether=new float[Count];
            struct Edge { public int a,b;public float length,compliance,lambda; }
            readonly Edge[] edges;
            public readonly SkinnedMeshRenderer drawable;
            readonly Mesh mesh;
            public float scale=1,lastDt=DT;
            public Flap(GaloRig rig,BinaryReader r){
                var source=CharacterRig.RendererAt(rig.Joint(CharacterRig.Name(r)));
                var skinObject=new GameObject("PhysicalCloth");skinObject.transform.SetParent(source.transform,false);
                drawable=skinObject.AddComponent<SkinnedMeshRenderer>();drawable.sharedMaterials=source.sharedMaterials;source.enabled=false;
                int len=r.ReadInt32();var vertices=new Vector3[len];var normals=new Vector3[len];var uv=new Vector2[len];var weights=new BoneWeight[len];
                for(int i=0;i<len;i++){
                    vertices[i]=CharacterRig.V(r);normals[i]=CharacterRig.V(r);uv[i]=new Vector2(r.ReadSingle(),r.ReadSingle());
                    weights[i]=new BoneWeight{boneIndex0=r.ReadInt32(),boneIndex1=r.ReadInt32(),boneIndex2=r.ReadInt32(),boneIndex3=r.ReadInt32(),weight0=r.ReadSingle(),weight1=r.ReadSingle(),weight2=r.ReadSingle(),weight3=r.ReadSingle()};
                    var w=weights[i];float sum=w.weight0+w.weight1+w.weight2+w.weight3;if(sum<=0)throw new InvalidDataException("Peso de pele");w.weight0/=sum;w.weight1/=sum;w.weight2/=sum;w.weight3/=sum;weights[i]=w;
                }
                int indices=r.ReadInt32();var triangles=new int[indices];for(int i=0;i<indices;i++)triangles[i]=r.ReadInt32();
                if(r.ReadInt32()!=Count)throw new InvalidDataException("Grelha de tecido");
                var binds=new Matrix4x4[Count];
                for(int i=0;i<Count;i++){
                    rest[i]=CharacterRig.V(r);var b=new GameObject("Cloth_"+i).transform;b.SetParent(drawable.transform,false);b.localPosition=rest[i];bones[i]=b;binds[i]=Matrix4x4.Translate(-rest[i]);
                }
                mesh=new Mesh{name="Approved scarf skin",indexFormat=UnityEngine.Rendering.IndexFormat.UInt32,vertices=vertices,normals=normals,uv=uv,triangles=triangles,boneWeights=weights,bindposes=binds};
                mesh.RecalculateTangents();mesh.RecalculateBounds();var bounds=mesh.bounds;bounds.Expand(.7f);
                drawable.sharedMesh=mesh;drawable.bones=bones;drawable.localBounds=bounds;drawable.updateWhenOffscreen=true;
                var list=new List<Edge>();
                void Add(int a,int b,float c)=>list.Add(new Edge{a=a,b=b,length=Vector3.Distance(rest[a],rest[b]),compliance=c});
                for(int y=0;y<NY;y++)for(int x=0;x<NX;x++){
                    int i=y*NX+x;restFrames[i]=Frame(rest,i);
                    if(y>0)tether[i]=tether[i-NX]+Vector3.Distance(rest[i],rest[i-NX]);
                    if(x+1<NX)Add(i,i+1,.000000018f);if(y+1<NY)Add(i,i+NX,.000000018f);
                    if(x+1<NX&&y+1<NY){Add(i,i+NX+1,.00000007f);Add(i+1,i+NX,.00000007f);}
                    if(x+2<NX)Add(i,i+2,.0000028f);if(y+2<NY)Add(i,i+2*NX,.0000028f);
                }
                edges=list.ToArray();Reset();
            }
            static Quaternion Frame(Vector3[] grid,int i){
                int x=i%NX,y=i/NX;
                var dx=grid[y*NX+Mathf.Min(x+1,NX-1)]-grid[y*NX+Mathf.Max(x-1,0)];
                var dy=grid[Mathf.Min(y+1,NY-1)*NX+x]-grid[Mathf.Max(y-1,0)*NX+x];
                var a=dx.normalized;var n=Vector3.Cross(a,dy).normalized;
                return n.sqrMagnitude<.5f?Quaternion.identity:Quaternion.LookRotation(n,Vector3.Cross(n,a).normalized);
            }
            public Vector3 Pin(int i)=>drawable.transform.TransformPoint(rest[i]);
            public void Reset(){
                scale=drawable.transform.lossyScale.x;lastDt=DT;
                for(int i=0;i<Count;i++)positions[i]=previous[i]=Pin(i);
                for(int i=0;i<Pins;i++)pinPrevious[i]=positions[i];UpdateSkin();
            }
            public void Begin(float dt,float fraction){
                for(int i=0;i<Pins;i++)positions[i]=previous[i]=Vector3.Lerp(pinPrevious[i],Pin(i),fraction);
                float drag=Mathf.Exp(-4.2f*dt);
                for(int i=Pins;i<Count;i++){
                    var p=positions[i];var vel=(p-previous[i])*drag*(dt/lastDt);
                    positions[i]=p+Vector3.ClampMagnitude(vel,1.5f*dt)+Vector3.down*9.8f*dt*dt;previous[i]=p;
                }
                lastDt=dt;for(int i=0;i<edges.Length;i++)edges[i].lambda=0;
            }
            public void Solve(float dt){
                for(int i=0;i<edges.Length;i++){
                    ref Edge e=ref edges[i];float wa=e.a<Pins?0:1,wb=e.b<Pins?0:1;
                    if(wa+wb==0)continue;var d=positions[e.b]-positions[e.a];float l=d.magnitude;if(l<.000001f)continue;
                    float alpha=e.compliance/(dt*dt),dl=(-(l-e.length*scale)-alpha*e.lambda)/(wa+wb+alpha);
                    e.lambda+=dl;var correction=d*(dl/l);positions[e.a]-=correction*wa;positions[e.b]+=correction*wb;
                }
                for(int i=Pins;i<Count;i++){var anchor=positions[i%NX];var d=positions[i]-anchor;float limit=tether[i]*scale*1.025f;if(d.sqrMagnitude>limit*limit)positions[i]=anchor+d.normalized*limit;}
            }
            public void Collide(Field[] fields,float margin){
                for(int i=Pins;i<Count;i++)foreach(var field in fields){
                    var before=positions[i];var after=field.Project(before,margin);if((after-before).sqrMagnitude<1e-14f)continue;
                    positions[i]=after;var n=(after-before).normalized;var v=after-previous[i];float vn=Vector3.Dot(v,n);
                    previous[i]=after-(v-n*vn)*.82f-n*Mathf.Max(0,vn)*.25f;
                }
            }
            public void Finish(){for(int i=0;i<Pins;i++)pinPrevious[i]=Pin(i);UpdateSkin();}
            void UpdateSkin(){
                for(int i=0;i<Count;i++)local[i]=drawable.transform.InverseTransformPoint(positions[i]);
                for(int i=0;i<Count;i++){bones[i].localPosition=local[i];bones[i].localRotation=Frame(local,i)*Quaternion.Inverse(restFrames[i]);}
            }
            public void Dispose(){if(mesh)UnityEngine.Object.Destroy(mesh);}
        }
        public GaloCloth(GaloRig rig,TextAsset sdf,TextAsset geometry){
            using(var r=CharacterRig.Read(sdf,"DBF1")){fields=new Field[r.ReadInt32()];for(int i=0;i<fields.Length;i++)fields[i]=new Field(rig,r);}
            using(var r=CharacterRig.Read(geometry,"DBC1")){flaps=new Flap[r.ReadInt32()];for(int i=0;i<flaps.Length;i++)flaps[i]=new Flap(rig,r);}
        }
        public void SetColor(Color color){foreach(var f in flaps)CharacterRig.SetColor(f.drawable,color);}
        public void Reset(){accumulator=0;foreach(var field in fields)field.Reset();foreach(var flap in flaps)flap.Reset();}
        public void Advance(float dt){
            if(dt<=0)return;foreach(var f in flaps)if(Vector3.Distance(f.Pin(0),f.pinPrevious[0])>.42f*f.scale){Reset();break;}
            accumulator=Mathf.Min(accumulator+dt,DT*6);int count=Mathf.Min(Mathf.FloorToInt((accumulator+.0000001f)/DT),6);if(count==0)return;
            float travel=0;foreach(var f in flaps)travel=Mathf.Max(travel,Vector3.Distance(f.Pin(0),f.pinPrevious[0]));
            int adaptive=Mathf.Clamp(Mathf.CeilToInt(travel/.022f),count,14),iterations=adaptive>count?12:8;float step=DT*count/adaptive;
            foreach(var field in fields)field.Begin();
            for(int sub=0;sub<adaptive;sub++){
                float fraction=(sub+1f)/adaptive;foreach(var field in fields)field.Update(fraction);foreach(var f in flaps)f.Begin(step,fraction);
                for(int iter=0;iter<iterations;iter++){
                    foreach(var f in flaps){f.Solve(step);if(iter%3==2||iter==iterations-1)f.Collide(fields,Contact);}
                    if(iter==iterations-2)SelfContact();
                }
                foreach(var f in flaps)f.Collide(fields,Contact);
            }
            accumulator-=DT*count;foreach(var field in fields)field.Finish();foreach(var f in flaps)f.Finish();
        }
        void SelfContact(){
            // Only 80 free particles across both flaps; exact pair checks avoid
            // allocating a hash dictionary every step.
            for(int side=0;side<flaps.Length;side++)for(int i=Pins;i<Count;i++){
                var a=flaps[side];
                for(int s=0;s<=side;s++){var b=flaps[s];int end=s==side?i:Count;
                    for(int j=Pins;j<end;j++){
                        if(side==s&&Vector3.Distance(a.rest[i],b.rest[j])*a.scale<Separation*1.6f)continue;
                        var d=a.positions[i]-b.positions[j];float l2=d.sqrMagnitude;
                        if(l2<Separation*Separation&&l2>1e-12f){float l=Mathf.Sqrt(l2);var correction=d*((Separation-l)*.5f/l);a.positions[i]+=correction;b.positions[j]-=correction;}
                    }
                }
            }
        }
        public void Dispose(){foreach(var f in flaps)f.Dispose();}
    }
}
