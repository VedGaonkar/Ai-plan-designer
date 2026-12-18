using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using Autodesk.Revit.UI;
using Autodesk.Revit.Attributes;

namespace Jarvis;

[Transaction(TransactionMode.Manual)]
public class Import : IExternalCommand {
    static readonly Build Handler = new();
    static ExternalEvent pending;
    public Result Execute(ExternalCommandData data, ref string message, ElementSet elements) {
        try {
            if (data.Application.Application.VersionNumber != "2026") throw new Exception("Requires Revit 2026");
            if (Handler.Job != null) return Result.Cancelled;
            var picker = new Microsoft.Win32.OpenFileDialog { Filter="JARVIS concept|*.jarvis.json" };
            if (picker.ShowDialog()!=true) return Result.Cancelled;
            var path=picker.FileName;
            if (new FileInfo(path).Length>2000000) throw new Exception("Oversized job");
            var job=JsonSerializer.Deserialize<JobData>(File.ReadAllText(path));
            job.Validate();
            var answer=TaskDialog.Show("JARVIS",$"Create a separate concept RVT for option {job.option}, {job.levels.Length} floors?\n{path}\nTemplate wall, slab, flat roof and opening types. Gross envelope only. Stair zones require separate review. Review all dimensions.",
                TaskDialogCommonButtons.Yes|TaskDialogCommonButtons.No,TaskDialogResult.No);
            if(answer!=TaskDialogResult.Yes) return Result.Cancelled;
            pending ??= ExternalEvent.Create(Handler);
            Handler.IncludeStairs=job.levels.Length>1 && TaskDialog.Show("Template stair study",
                "Try straight stairs and railings using the new project template? This cuts openings in upper slabs. Verify all landings, clearances, access and risers. If the template cannot fit, import again without stairs.",
                TaskDialogCommonButtons.Yes|TaskDialogCommonButtons.No,TaskDialogResult.No)==TaskDialogResult.Yes;
            Handler.Job=job;
            Handler.Parent=Path.GetDirectoryName(path);
            if(pending.Raise()!=ExternalEventRequest.Accepted) throw new Exception("Event not accepted");
            return Result.Succeeded;
        } catch(Exception e){ Handler.Job=null; message=e.Message; return Result.Failed; }
    }
}

public record Zone(string name,double x,double y,double w,double d);
public record Storey(int index,Zone[] rooms);
public record Brief(double height);
public record JobData(int schema,string units,bool concept,string option,double width,double depth,Brief brief,Storey[] levels) {
    public void Validate(){
        if(schema!=1 || units!="m" || !concept || option is not ("A" or "B") ||
           width is <=0 or >1000 || depth is <=0 or >1000 || brief.height is <=0 or >100 ||
           levels.Length is <1 or >6) throw new Exception("Invalid concept header");
        for(int i=0;i<levels.Length;i++){
            var floor=levels[i];
            if(floor.index!=i || floor.rooms.Length is <3 or >60 || floor.rooms.Count(r=>r.name=="Hall")!=1)
                throw new Exception("Invalid floor");
            foreach(var r in floor.rooms){
                if(string.IsNullOrWhiteSpace(r.name)||r.name.Length>50||r.w<1||r.d<1||r.x<0||r.y<0||
                   r.x+r.w>width+.00001||r.y+r.d>depth+.00001) throw new Exception("Invalid room");
                foreach(var s in floor.rooms)
                    if(!ReferenceEquals(r,s) && Math.Min(r.x+r.w,s.x+s.w)-Math.Max(r.x,s.x)>.00001 &&
                       Math.Min(r.y+r.d,s.y+s.d)-Math.Max(r.y,s.y)>.00001)throw new Exception("Overlap");
            }
            if(Math.Abs(floor.rooms.Sum(r=>r.w*r.d)-width*depth)>.0001)throw new Exception("Area mismatch");
        }
    }
}
public class Build : IExternalEventHandler {
    public JobData Job;
    public string Parent;
    public bool IncludeStairs;
    sealed class ReviewFailures : IFailuresPreprocessor {
        public FailureProcessingResult PreprocessFailures(FailuresAccessor failures) =>
            FailureProcessingResult.Continue;
    }
    static void MakeStair(Document doc, Level lower, Level upper, Zone zone) {
        using var scope=new StairsEditScope(doc,"JARVIS | template stair study");
        ElementId id=scope.Start(lower.Id,upper.Id);
        using(var t=new Transaction(doc,"Straight flight")){
            t.Start();
            var stair=(Stairs)doc.GetElement(id);
            double length=(stair.DesiredRisersNumber-1)*stair.ActualTreadDepth;
            if(length<=0 || length>=F(zone.d))throw new Exception("Stair template exceeds the reserved zone");
            var start=new XYZ(F(zone.x+zone.w/2),F(zone.y+zone.d/2)-length/2,lower.Elevation);
            var run=StairsRun.CreateStraightRun(doc,id,Line.CreateBound(start,start+length*XYZ.BasisY),StairsRunJustification.Center);
            if(run.ActualRunWidth>=F(zone.w))throw new Exception("Stair wider than reservation");
            if(t.Commit()!=TransactionStatus.Committed)throw new Exception("Stair transaction failed");
        }
        scope.Commit(new ReviewFailures());
        var finished=(Stairs)doc.GetElement(id);
        if(finished==null || finished.ActualRisersNumber!=finished.DesiredRisersNumber)
            throw new Exception("Incomplete stair. Check template settings");
        if(finished.GetAssociatedRailings().Count==0){
            using var t=new Transaction(doc,"Stair rails");
            t.Start();
            Railing.Create(doc,id,Types<RailingType>(doc).First().Id,RailingPlacementPosition.Treads);
            if(t.Commit()!=TransactionStatus.Committed)throw new Exception("Railing transaction failed");
        }
    }
    public string GetName()=>"JARVIS concept generation";
    static double F(double m)=>UnitUtils.ConvertToInternalUnits(m,UnitTypeId.Meters);
    static XYZ P(double x,double y,double z=0)=>new(F(x),F(y),F(z));
    static IEnumerable<T> Types<T>(Document d) where T:Element =>
        new FilteredElementCollector(d).OfClass(typeof(T)).Cast<T>();
    public void Execute(UIApplication ui){
        Document doc=null;
        try {
            var j=Job;
            string folder=Path.Combine(Parent,"BIM-"+Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(folder);
            doc=ui.Application.NewProjectDocument(UnitSystem.Metric);
            using var t=new Transaction(doc,"JARVIS | concept only");
            t.Start();
            double w=j.width,d=j.depth,h=j.brief.height;
            var wt=Types<WallType>(doc).First(a=>a.Kind==WallKind.Basic);
            var ft=Types<FloorType>(doc).First(a=>!a.IsFoundationSlab);
            var rt=Types<RoofType>(doc).First();
            ViewFamilyType V(ViewFamily f)=>Types<ViewFamilyType>(doc).First(a=>a.ViewFamily==f);
            var warnings=new List<string>();
            FamilySymbol Symbol(BuiltInCategory c) {
                var s=new FilteredElementCollector(doc).OfCategory(c).OfClass(typeof(FamilySymbol))
                    .Cast<FamilySymbol>().FirstOrDefault(a=>a.Family.FamilyPlacementType==FamilyPlacementType.OneLevelBasedHosted);
                if(s==null)warnings.Add("Missing wall-hosted "+c);
                else if(!s.IsActive)s.Activate();
                return s;
            }
            var door=Symbol(BuiltInCategory.OST_Doors);
            var window=Symbol(BuiltInCategory.OST_Windows);
            doc.Regenerate();
            Level LevelAt(int i) {
                double z=F(i*h);
                var level=Types<Level>(doc).FirstOrDefault(a=>Math.Abs(a.Elevation-z)<.00001)??Level.Create(doc,z);
                return level;
            }
            var corners=new[]{P(0,0),P(w,0),P(w,d),P(0,d)};
            var perimeter=Enumerable.Range(0,4).Select(i=>(Curve)Line.CreateBound(corners[i],corners[(i+1)%4])).ToList();
            foreach(var edge in perimeter)Grid.Create(doc,(Line)edge);
            foreach(var floor in j.levels){
                int i=floor.index;
                var level=LevelAt(i);
                var view=ViewPlan.Create(doc,V(ViewFamily.FloorPlan).Id,level.Id);
                view.Name="JARVIS L"+i;
                var slab=perimeter;
                if(IncludeStairs && i>0){
                    var s=floor.rooms.Single(r=>r.name=="Stair");
                    if(s.x!=0 || Math.Abs(s.y+s.d-d)>.00001)throw new Exception("Unexpected stair location");
                    var cut=new[]{P(0,0),P(w,0),P(w,d),P(s.w,d),P(s.w,s.y),P(0,s.y)};
                    slab=Enumerable.Range(0,6).Select(k=>(Curve)Line.CreateBound(cut[k],cut[(k+1)%6])).ToList();
                }
                Floor.Create(doc,new List<CurveLoop>{CurveLoop.Create(slab)},ft.Id,level.Id);
                Wall Segment(double x,double y,double u,double v)=>Wall.Create(doc,
                    Line.CreateBound(P(x,y,i*h),P(u,v,i*h)),wt.Id,level.Id,F(h),0,false,false);
                var hall=floor.rooms.Single(r=>r.name=="Hall");
                var front=Segment(0,0,w,0);
                Segment(0,d,w,d);
                var outer=new[]{Segment(0,0,0,d),Segment(w,0,w,d)};
                var inner=new[]{Segment(hall.x,0,hall.x,d),Segment(hall.x+hall.w,0,hall.x+hall.w,d)};
                void Insert(FamilySymbol symbol,Wall host,double x,double y,double sill=0){
                    if(symbol!=null)doc.Create.NewFamilyInstance(P(x,y,i*h+sill),symbol,host,level,Autodesk.Revit.DB.Structure.StructuralType.NonStructural);
                }
                if(i==0)Insert(door,front,hall.x+hall.w/2,0);
                foreach(var r in floor.rooms.Where(r=>r.name!="Hall")){
                    int k=r.x==0?0:1;
                    if(r.y>0)Segment(r.x,r.y,r.x+r.w,r.y);
                    Insert(door,inner[k],k==0?hall.x:hall.x+hall.w,r.y+r.d/2);
                    if(r.name is not ("Stair" or "Parking" or "Terrace" or "Balcony" or "Unassigned"))
                        Insert(window,outer[k],k==0?0:w,r.y+r.d/2,h*.33);
                }
                doc.Regenerate();
                foreach(var r in floor.rooms){
                    var room=doc.Create.NewRoom(level,new UV(F(r.x+r.w/2),F(r.y+r.d/2)));
                    room.Name=r.name;
                }
                if(i==0){
                    var marker=ElevationMarker.CreateElevationMarker(doc,V(ViewFamily.Elevation).Id,P(w/2,-4),100);
                    marker.CreateElevation(doc,view.Id,1);
                }
            }
            var outline=new CurveArray();
            foreach(var c in perimeter)outline.Append(c);
            doc.Create.NewFootPrintRoof(outline,LevelAt(j.levels.Length),rt,out ModelCurveArray boundaries);
            View3D.CreateIsometric(doc,V(ViewFamily.ThreeDimensional).Id);
            var box=new BoundingBoxXYZ{Transform=Transform.CreateTranslation(P(w/2,d/2))};
            var tr=box.Transform;
            tr.BasisX=XYZ.BasisX; tr.BasisY=XYZ.BasisZ; tr.BasisZ=-XYZ.BasisY;
            box.Transform=tr; box.Min=P(-w/2-1,-1,0); box.Max=P(w/2+1,h*j.levels.Length+2,d/2+1);
            ViewSection.CreateSection(doc,V(ViewFamily.Section).Id,box);
            var schedule=ViewSchedule.CreateSchedule(doc,new ElementId(BuiltInCategory.OST_Rooms));
            var def=schedule.Definition;
            foreach(var p in new[]{BuiltInParameter.ROOM_NUMBER,BuiltInParameter.ROOM_NAME,BuiltInParameter.ROOM_AREA}){
                var field=def.GetSchedulableFields().FirstOrDefault(a=>a.ParameterId.Value==(long)p);
                if(field!=null)def.AddField(field);
            }
            doc.ProjectInformation.Name="JARVIS concept "+j.option;
            if(t.Commit()!=TransactionStatus.Committed)throw new Exception("Transaction failed");
            if(IncludeStairs){
                for(int i=1;i<j.levels.Length;i++)
                    MakeStair(doc,LevelAt(i-1),LevelAt(i),j.levels[i].rooms.Single(r=>r.name=="Stair"));
                warnings.Add("Template stair study only. Resolve stair access, slab openings, headroom and landings.");
            }
            doc.SaveAs(Path.Combine(folder,"Concept.rvt"),new SaveAsOptions{OverwriteExistingFile=false});
            schedule.Export(folder,"Rooms.txt",new ViewScheduleExportOptions());
            File.WriteAllText(Path.Combine(folder,"Review.txt"),doc.ProjectInformation.Name+"\nGross shell only. Verify all openings and types.\n"+string.Join("\n",warnings));
            TaskDialog.Show("JARVIS",folder+"\n"+string.Join("\n",warnings));
        }catch(Exception ex){TaskDialog.Show("JARVIS import failed",ex.Message);}
        finally{Job=null;if(doc!=null && doc.IsValidObject)doc.Close(false);}
    }
}
