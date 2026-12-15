const fs=require('node:fs');
const {buildSync}=require('esbuild');
const script=buildSync({entryPoints:[__dirname+'/car.js'],bundle:true,minify:true,write:false,legalComments:'none'}).outputFiles[0].text;
const license=fs.readFileSync(__dirname+'/node_modules/three/LICENSE','utf8');
process.stdout.write('/* Three.js\n'+license+'*/\n'+script);
