import {readFile,writeFile} from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
const helper=await readFile(new URL('./glm-ordinary-adapter.mjs',import.meta.url),'utf8');

export function patchCouncil(source){
 let s=source;
 const replace=(old,next)=>{
   if(s.split(old).length!==2)throw new Error('Missing or ambiguous Council anchor: '+old.slice(0,120));
   s=s.replace(old,()=>next);
 };
 replace("const keyedOnly=id=>(directOpenrouterIds.has(id)&&!kiloEliteIds.has(id))||id===cfAiId;",
 helper+"\nconst keyedOnly=id=>(directOpenrouterIds.has(id)&&!kiloEliteIds.has(id))||id===cfAiId||id===glmOrdinaryId;");
 replace("const modelsById = new Map([","const modelsById = new Map([\n  [glmOrdinaryId,{name:'GLM 5.3 Flash',model:'GLM 5.3 Flash',endpoint:glmOrdinaryEndpoint}],");
 replace("const modelPriority = [","const modelPriority = [glmOrdinaryId,");
 replace("const providerName = endpoint => ({","const providerName = endpoint => ({[glmOrdinaryEndpoint]:'GLM Free',");
 replace("this.openrouterInFlight=0;",`this.openrouterInFlight=0;
    const glmProvider=env.COUNCIL_GLM_PROVIDER;
    const glmKey=glmProvider==='orca'?env.COUNCIL_ORCAROUTER_KEY:glmProvider==='beat'?env.COUNCIL_BEATAPI_KEY:null;
    this.glmFreeProvider=env.COUNCIL_GLM_FREE_ENABLED==='verified'&&['orca','beat'].includes(glmProvider)&&typeof glmKey==='string'&&glmKey.trim()?glmProvider:null;
    this.glmFreeKey=this.glmFreeProvider?glmKey.trim():'';`);
 replace("this.sql.exec('CREATE TABLE IF NOT EXISTS openrouter_quota (day TEXT PRIMARY KEY, used INTEGER NOT NULL)');","this.sql.exec('CREATE TABLE IF NOT EXISTS openrouter_quota (day TEXT PRIMARY KEY, used INTEGER NOT NULL)');\n    this.sql.exec('CREATE TABLE IF NOT EXISTS glm_free_quota (day TEXT PRIMARY KEY, used INTEGER NOT NULL)');");
 replace("...(this.workersAi?[{id:cfAiId,family:'glm',name:'GLM 4.7 Flash · Workers AI',experimental:false}]:[])];","...(this.workersAi?[{id:cfAiId,family:'glm',name:'GLM 4.7 Flash · Workers AI',experimental:false}]:[]),...(this.glmFreeProvider?[{id:glmOrdinaryId,family:'glm',name:'GLM 5.3 Flash',experimental:false,providers:[glmOrdinaryRoutes[this.glmFreeProvider].name]}]:[])];");
 replace("availableModel(id) { return freeModel(id) ||","availableModel(id) { return (id===glmOrdinaryId&&Boolean(this.glmFreeProvider)) || freeModel(id) ||");
 replace("'Workers AI':{used:used('workers_ai_quota'),limit:20}};","'Workers AI':{used:used('workers_ai_quota'),limit:20},'GLM Free':{used:used('glm_free_quota'),limit:12}};");
 replace("    if(model===cfAiId){",`    if(model===glmOrdinaryId){
      if(!this.glmFreeProvider)return {error:'GLM: rotta non attivata.',skipped:true};
      const pause=until=>this.sql.exec('INSERT INTO model_pauses VALUES (?,?) ON CONFLICT(id) DO UPDATE SET retry_at=max(retry_at,excluded.retry_at)','provider:'+glmOrdinaryEndpoint,until);
      const result=await glmOrdinaryCompletion({provider:this.glmFreeProvider,key:this.glmFreeKey,system,prompt,signal,reserve:()=>this.storage.transactionSync(()=>{
        const day=UTCday(),now=Date.now();
        if(this.primaryRetryAt(model)||(this.first('SELECT used FROM glm_free_quota WHERE day=?',day)?.used||0)>=12)return false;
        this.sql.exec('INSERT INTO glm_free_quota VALUES (?,1) ON CONFLICT(day) DO UPDATE SET used=used+1',day);
        // Shared conservative one-call-per-65s gate, including concurrent or failed calls.
        pause(now+65000);return true;
      })});
      if(result.unsafeCost||[401,402,403,429,503].includes(result.httpStatus)||result.retryAfter){
        const until=result.unsafeCost?Date.now()+86400000:retryTime(result.retryAfter,3600000);
        pause(until);return {...result,retryAt:until};
      }
      return result;
    }
    if(model===cfAiId){`);
 return s;
}

if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
 if(process.argv.length!==4)throw Error('Usage: patch-glm-ordinary.mjs input.mjs output.mjs');
 await writeFile(process.argv[3],patchCouncil(await readFile(process.argv[2],'utf8')));
}
