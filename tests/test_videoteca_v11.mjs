import test from "node:test";
import assert from "node:assert/strict";
import {normalizeRelease} from "../docs/videoteca_v11.js";

const base="https://github.com/GGIANLUCAA/Tra-le-pagine-/releases/download/";
const example={
  tag_name:"tlp-video-01_scacchi-39171898138",
  name:"Tra le Pagine · La novella degli scacchi",
  draft:false,prerelease:false,
  published_at:"2026-10-20T04:09:00Z",
  assets:[{name:"TRA_LE_PAGINE_VIDEO.mp4",size:4_000_000,state:"uploaded",
    browser_download_url:base+"tlp-video-01_scacchi-39171898138/TRA_LE_PAGINE_VIDEO.mp4"}]
};

test("recognizes only approved tag + actual uploaded MP4",()=>{
  const video=normalizeRelease(example);
  assert.equal(video.slug,"01_scacchi");
  assert.equal(video.run,"39171898138");
  assert.match(video.url,/TRA_LE_PAGINE_VIDEO\.mp4$/);
  assert.equal(video.public,true);
});
test("never treats random GitHub release or source code as episode video",()=>{
  for(const tag of ["v10.0","tlp-video-../secret-39171898138","tlp-video-01_scacchi-noid"]){
    assert.equal(normalizeRelease({...example,tag_name:tag}),null);
  }
});
test("drafts and prereleases not shown in studio",()=>{
  assert.equal(normalizeRelease({...example,draft:true}),null);
  assert.equal(normalizeRelease({...example,prerelease:true}),null);
});
test("invalid asset host, extension, size or upload state rejected",()=>{
  for(const asset of [
    {...example.assets[0],name:"raw.zip"},
    {...example.assets[0],browser_download_url:"https://evil.invalid/file.mp4"},
    {...example.assets[0],size:150_000_000},
    {...example.assets[0],state:"new"},
  ])assert.equal(normalizeRelease({...example,assets:[asset]}),null);
});
test("no MP4 means no fake playable video",()=>{
  assert.equal(normalizeRelease({...example,assets:[]}),null);
});

test("production releases (storia-*, wow-lab-*, …) with MP4 and JPG appear",()=>{
  const video=normalizeRelease({
    tag_name:"storia-rivive-parigi-1900-new-real-film-v71",
    name:"La Storia Rivive: Paris 1896-1900 V71",
    draft:false,prerelease:false,
    published_at:"2026-11-12T10:00:00Z",
    assets:[
      {name:"COPERTINA.jpg",size:200_000,state:"uploaded",
        browser_download_url:base+"storia-rivive-parigi-1900-new-real-film-v71/COPERTINA.jpg"},
      {name:"LA_STORIA_RIVIVE_PARIGI_1900_V71.mp4",size:2_000_000,state:"uploaded",
        browser_download_url:base+"storia-rivive-parigi-1900-new-real-film-v71/LA_STORIA_RIVIVE_PARIGI_1900_V71.mp4"}
    ]
  });
  assert.equal(video.slug,"storia-rivive-parigi-1900-new-real-film-v71");
  assert.equal(video.title,"Paris 1896-1900 V71");
  assert.match(video.url,/LA_STORIA_RIVIVE_PARIGI_1900_V71\.mp4$/);
  assert.match(video.cover,/COPERTINA\.jpg$/);
  assert.equal(video.run,"");
});
test("prerelease or draft production releases stay hidden",()=>{
  const baseRelease={
    tag_name:"wow-lab-madame-x-silhouette-v1-20261030",draft:false,prerelease:true,
    assets:[{name:"X.mp4",size:2_000_000,state:"uploaded",browser_download_url:base+"wow-lab-madame-x-silhouette-v1-20261030/X.mp4"}]
  };
  assert.equal(normalizeRelease({...baseRelease}),null);
  assert.equal(normalizeRelease({...baseRelease,prerelease:false,draft:true}),null);
});
test("generic version tags never become episodes",()=>{
  for(const tag of ["v10.0","1.2.3","main-20261101","random-notes"]){
    assert.equal(normalizeRelease({tag_name:tag,draft:false,prerelease:false,
      assets:[{name:"X.mp4",size:2_000_000,state:"uploaded",browser_download_url:base+tag+"/X.mp4"}]}),null);
  }
});
