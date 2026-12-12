"use strict";
const $=id=>document.getElementById(id);
let busy=false, result=null, previousAudio=null;
function selectTab(tab){
  for(const id of ["tts","stt"]){
    $(id).hidden=id!==tab;
    $("tab-"+id).setAttribute("aria-selected",String(id===tab));
  }
}
$("tab-tts").onclick=()=>selectTab("tts");
$("tab-stt").onclick=()=>selectTab("stt");
$("text").oninput=()=>{$("count").textContent=$("text").value.length+" / 5000"};
$("speed").oninput=()=>{$("rate").textContent=$("speed").value};
function status(id,message,error=false){$(id).textContent=message;$(id).classList.toggle("error",error)}
async function api(path,opts={}){
  const headers={...opts.headers};
  if($("key").value) headers["X-API-Key"]=$("key").value;
  const response=await fetch(path,{...opts,headers});
  if(!response.ok){
    let message="HTTP "+response.status;
    try{const data=await response.json();message=typeof data.detail==="string"?data.detail:message}catch{}
    throw new Error(message);
  }
  return response;
}
async function health(){
  try{
    const h=await (await fetch("/api/health")).json();
    $("health").textContent=(h.busy?"Server sibuk":"Server online")+" • whisper.cpp "+h.model+(h.auth_required?" • API key wajib":" • lokal");
    $("limits").textContent="Maksimum "+h.max_upload_mb+" MB / "+Math.round(h.max_audio_seconds/60)+" menit.";
  }catch{$("health").textContent="Server tidak tersedia"}
}
health();
async function run(id,fn){
  if(busy)return;busy=true;
  $("generate").disabled=$("transcribe").disabled=true;
  status(id,"Sedang diproses… Loading model pertama dapat memerlukan waktu.");
  try{await fn();status(id,"Selesai.")}catch(e){status(id,e.message,true)}
  finally{busy=false;$("generate").disabled=$("transcribe").disabled=false;health()}
}
$("generate").onclick=()=>run("tts-status",async()=>{
  if(!$("text").value.trim())throw Error("Masukkan naskah dahulu.");
  $("audio-result").hidden=true;
  const r=await api("/api/tts",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text:$("text").value,voice:$("voice").value,speed:Number($("speed").value)})});
  if(previousAudio)URL.revokeObjectURL(previousAudio);
  previousAudio=URL.createObjectURL(await r.blob());
  $("audio").src=$("wav-link").href=previousAudio;
  $("audio-result").hidden=false;
});
$("transcribe").onclick=()=>run("stt-status",async()=>{
  const file=$("file").files[0];if(!file)throw Error("Pilih file terlebih dahulu.");
  $("transcript-result").hidden=true;
  const body=new FormData();body.append("file",file);body.append("language",$("language").value);
  result=await (await api("/api/transcribe",{method:"POST",body})).json();
  $("transcript").value=result.text;
  $("detected").textContent="Bahasa: "+result.language+" · "+result.duration.toFixed(1)+" detik · "+result.segments.length+" segmen";
  $("segments").replaceChildren();
  for(const seg of result.segments){
    const row=document.createElement("div");row.className="segment";
    const time=document.createElement("time");time.textContent=stamp(seg.start,".")+" – "+stamp(seg.end,".");
    const text=document.createElement("div");text.textContent=seg.text;row.append(time,text);$("segments").append(row);
  }
  $("transcript-result").hidden=false;
});
function stamp(s,sep){
  let ms=Math.max(0,Math.round(s*1000));const h=Math.floor(ms/3600000);ms%=3600000;const m=Math.floor(ms/60000);ms%=60000;const sec=Math.floor(ms/1000);
  return [h,m,sec].map(v=>String(v).padStart(2,"0")).join(":")+sep+String(ms%1000).padStart(3,"0");
}
function download(fmt){
  if(!result)return;
  let data=result.text;if(fmt==="json")data=JSON.stringify(result,null,2);
  if(fmt==="srt"||fmt==="vtt"){
    data=(fmt==="vtt"?"WEBVTT\n\n":"")+result.segments.map((s,i)=>(fmt==="srt"?(i+1)+"\n":"")+stamp(s.start,fmt==="srt"?",":".")+" --> "+stamp(s.end,fmt==="srt"?",":".")+"\n"+s.text+"\n").join("\n");
  }
  const url=URL.createObjectURL(new Blob([data],{type:"text/plain;charset=utf-8"}));
  const a=document.createElement("a");a.href=url;a.download="transcript."+fmt;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
document.querySelectorAll("[data-format]").forEach(b=>b.onclick=()=>download(b.dataset.format));
$("copy").onclick=async()=>{try{await navigator.clipboard.writeText($("transcript").value);status("stt-status","Teks disalin.")}catch{$("transcript").select();status("stt-status","Pilih dan salin teks secara manual.")}};
