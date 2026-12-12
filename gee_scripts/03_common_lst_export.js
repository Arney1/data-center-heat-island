// Common Landsat protocol. Select one site and run both named Drive tasks.
var SITE_ID = 'h5_quincy2';
var FIRST_YEAR = 2013;
var LAST_YEAR = 2026;
// The campus coordinate table below comes from dip_pipeline/config.py.
var SITE_GEOMETRIES = {
  aws_pdx: {
    campus_bounds: [[-119.64171195208215, 45.81800973804475], [-119.63429296194695, 45.8180321700963], [-119.63383778657992, 45.81812409215994], [-119.62763950444914, 45.81813904683127], [-119.62761412100413, 45.81829961862225], [-119.62517331080058, 45.81832578921197], [-119.6251947684727, 45.82055398288432], [-119.62525404980258, 45.820627992663724], [-119.62750174095706, 45.82087099464729], [-119.62901450684146, 45.82087473313103], [-119.63007129719333, 45.82077753247144], [-119.63051117947177, 45.820598084653994], [-119.63057555248812, 45.82051583754439], [-119.63146068146304, 45.820508360528414], [-119.63154114773349, 45.82058686914621], [-119.63215805580691, 45.820762578508734], [-119.63524796059207, 45.82083360979578], [-119.64057482769564, 45.82081491736061], [-119.64174963524417, 45.82077005549056], [-119.64171195208215, 45.81800973804475]],
    buildings_multipolygon: [
      [[-119.63834382441334, 45.81937363830602], [-119.63423468020252, 45.81935868396625], [-119.63425613787464, 45.820330707696094], [-119.63834382441334, 45.82030827657055], [-119.63834382441334, 45.81937363830602]],
      [[-119.63411666300587, 45.81938111547438], [-119.629996789959, 45.81940354697348], [-119.63002897646717, 45.82036061584945], [-119.63411666300587, 45.82032323065526], [-119.63411666300587, 45.81938111547438]],
      [[-119.6383545532494, 45.81838664326721], [-119.63425613787464, 45.81838664326721], [-119.63424540903858, 45.819321298099304], [-119.63837601092152, 45.81929138938767], [-119.6383545532494, 45.81838664326721]],
      [[-119.63411666300587, 45.81837916596529], [-119.63001824763111, 45.81840907516693], [-119.63003970530323, 45.81935868396625], [-119.63410593416981, 45.81929886656709], [-119.63411666300587, 45.81837916596529]]
    ]
  },
  h5_quincy2: {
    campus_bounds: [[-119.82651628939323, 47.24827861001804], [-119.82653774706534, 47.246902109174705], [-119.82249, 47.24692395867382], [-119.82249, 47.24835143975411], [-119.82651628939323, 47.24827861001804]],
    buildings_multipolygon: [
      [[-119.82643067612527, 47.24811203106517], [-119.82642531170724, 47.24723806367303], [-119.82614636196969, 47.24725262991442], [-119.82617318405984, 47.24813388006522], [-119.82643067612527, 47.24811203106517]],
      [[-119.82614636196969, 47.24813023856584], [-119.8261302687156, 47.24725262991442], [-119.82581913246987, 47.24725262991442], [-119.8258244968879, 47.248126597066204], [-119.82614636196969, 47.24813023856584]],
      [[-119.8257869459617, 47.24811203106517], [-119.82576548828958, 47.24724534679423], [-119.82548653855203, 47.24725262991442], [-119.8255187250602, 47.24813388006522], [-119.8257869459617, 47.24811203106517]],
      [[-119.82548653855203, 47.24813388006522], [-119.825481174134, 47.24723442211206], [-119.82519149556039, 47.247241705233776], [-119.82515930905221, 47.24813023856584], [-119.82548653855203, 47.24813388006522]],
      [[-119.82513785138009, 47.24818486103025], [-119.82512712254403, 47.2469685874852], [-119.82451557888864, 47.246979512222175], [-119.8245263077247, 47.248206710000275], [-119.82513785138009, 47.24818486103025]],
      [[-119.82613848307184, 47.247253950994384], [-119.825805889154, 47.24722846007], [-119.82582198240809, 47.24812063512454], [-119.82615457632593, 47.248138842622275], [-119.82613848307184, 47.247253950994384]]
    ]
  },
  meta_prineville: {
    campus_bounds: [[-120.8976876145985, 44.30519933187746], [-120.89755886856578, 44.29816598165923], [-120.8899628526356, 44.29816598165923], [-120.89004868332408, 44.297582390729794], [-120.88888996902965, 44.29721380399638], [-120.88768833939098, 44.293834984462094], [-120.88721627060436, 44.29355852698711], [-120.88588589493297, 44.29361996209403], [-120.88537091080211, 44.29322063275026], [-120.8852421647694, 44.29288273656933], [-120.88519924942516, 44.292575556535944], [-120.88455551926158, 44.2924834022126], [-120.88331097427867, 44.29229909313216], [-120.88240975204967, 44.29266771071467], [-120.88180893723033, 44.291776880929696], [-120.87979191605113, 44.29229909313216], [-120.8791911012318, 44.292790582728], [-120.87678784195445, 44.295063668605046], [-120.87665909592174, 44.30151383859013], [-120.8864867097523, 44.301667405429804], [-120.88674420181773, 44.303909435545215], [-120.88987702194713, 44.30378658679728], [-120.89189404312633, 44.30516862038942], [-120.8976876145985, 44.30519933187746]],
    buildings_multipolygon: [
      [[-120.89650744263194, 44.30272700567562], [-120.89653962914012, 44.30195918131854], [-120.89263433281444, 44.30193614643267], [-120.89263433281444, 44.30269629289415], [-120.89650744263194, 44.30272700567562]],
      [[-120.89649671379588, 44.301437055019676], [-120.89648598495982, 44.30066921379189], [-120.8925914174702, 44.30066921379189], [-120.89262360397838, 44.301406341563364], [-120.89649671379588, 44.301437055019676]],
      [[-120.89654598349914, 44.299785935421006], [-120.8965030681549, 44.29903342995439], [-120.89261922950134, 44.299044947967886], [-120.89259240741119, 44.299766738972856], [-120.89654598349914, 44.299785935421006]],
      [[-120.89183765020721, 44.299518970478886], [-120.8905931052243, 44.29956504213833], [-120.89063602056854, 44.302997279094626], [-120.89183765020721, 44.30297424461608], [-120.89183765020721, 44.299518970478886]],
      [[-120.88919835653655, 44.299580399350106], [-120.88795381155364, 44.29954200631313], [-120.88792162504546, 44.30295888829202], [-120.88920908537261, 44.302989600936115], [-120.88919835653655, 44.299580399350106]],
      [[-120.88723292571294, 44.294129180384914], [-120.88594010096776, 44.29441331445461], [-120.88726575585135, 44.29774710646158], [-120.88838155480154, 44.29757049276927], [-120.88723292571294, 44.294129180384914]],
      [[-120.88372690514599, 44.29351187315725], [-120.88299734429394, 44.293680819680816], [-120.88423116044079, 44.296460688136406], [-120.8849714501289, 44.29628407057481], [-120.88372690514599, 44.29351187315725]],
      [[-120.88132364586865, 44.29195293457445], [-120.88046533898388, 44.29216796304614], [-120.88201029137646, 44.295424012248404], [-120.88273985222851, 44.295224354049665], [-120.88132364586865, 44.29195293457445]],
      [[-120.88132598519546, 44.297448228145846], [-120.88015654206497, 44.297448228145846], [-120.88016727090103, 44.30084987509842], [-120.8813152563594, 44.30084987509842], [-120.88132598519546, 44.297448228145846]],
      [[-120.8787403357051, 44.29745590702906], [-120.87751724839431, 44.2974712647925], [-120.87757089257461, 44.30084987509842], [-120.8787403357051, 44.300865231974115], [-120.8787403357051, 44.29745590702906]]
    ]
  }
};
var geometry = SITE_GEOMETRIES[SITE_ID];
var campus = ee.Geometry.Polygon([geometry.campus_bounds]);
var roofs = ee.FeatureCollection(geometry.buildings_multipolygon.map(function(ring) {
  return ee.Feature(ee.Geometry.Polygon([ring]));
})).geometry(1).intersection(campus, 1);
var b500 = campus.buffer(500, 1);
var b1000 = campus.buffer(1000, 1);
var b2000 = campus.buffer(2000, 1);
var zones = ee.FeatureCollection([
  ee.Feature(campus, {zona: '0_tapak_penuh'}),
  ee.Feature(roofs, {zona: '0a_bangunan'}),
  ee.Feature(campus.difference(roofs, 1), {zona: '0b_sisa_tapak'}),
  ee.Feature(b500.difference(campus, 1), {zona: '1_0-500m'}),
  ee.Feature(b1000.difference(b500, 1), {zona: '2_500-1000m'}),
  ee.Feature(b2000.difference(b1000, 1), {zona: '3_1-2km'})
]);
var bands = ['LST', 'NDVI', 'NDBI', 'EMIS'];
var grid = {crs: 'EPSG:32611', scale: 30, tileScale: 4};

function ratio(a, b, name) {
  return a.subtract(b).divide(a.add(b)).updateMask(a.add(b).neq(0)).rename(name);
}

function preprocess(img) {
  var clean = img.select('QA_PIXEL').bitwiseAnd(63).eq(0)
    .and(img.select('QA_RADSAT').eq(0))
    .and(img.select('ST_QA').multiply(0.01).lt(3))
    .and(img.select('ST_CDIST').multiply(0.01).gt(0.2));
  var sr = img.select(['SR_B4', 'SR_B5', 'SR_B6']).multiply(0.0000275).subtract(0.2);
  var lst = img.select('ST_B10').multiply(0.00341802).subtract(124.15).rename('LST');
  var stack = lst.addBands([
    ratio(sr.select('SR_B5'), sr.select('SR_B4'), 'NDVI'),
    ratio(sr.select('SR_B6'), sr.select('SR_B5'), 'NDBI'),
    img.select('ST_EMIS').multiply(0.0001).rename('EMIS')
  ]);
  return stack.updateMask(clean.and(stack.mask().reduce(ee.Reducer.min()))).toFloat()
    .copyProperties(img, ['LANDSAT_PRODUCT_ID', 'system:time_start']);
}

var archive = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
  .merge(ee.ImageCollection('LANDSAT/LC09/C02/T1_L2'))
  .filterBounds(b2000).filter(ee.Filter.eq('PROCESSING_LEVEL', 'L2SP'))
  .filter(ee.Filter.calendarRange(6, 9, 'month'));
var annual = [];
var manifests = [];
var years = [];
for (var year = FIRST_YEAR; year <= LAST_YEAR; year++) years.push(year);
years.forEach(function(year) {
  var start = ee.Date.fromYMD(year, 6, 1);
  var season = archive.filterDate(start, start.advance(4, 'month')).map(preprocess);
  // A fully masked image preserves band names in years without imagery.
  var empty = ee.Image.constant([0, 0, 0, 0]).rename(bands).toFloat()
    .updateMask(ee.Image.constant(0));
  var composite = season.merge(ee.ImageCollection.fromImages([empty])).median();
  var valid = composite.select('LST').mask().unmask(0, false).rename('valid_fraction');
  annual.push(composite.addBands(valid).reduceRegions({
    collection: zones, reducer: ee.Reducer.mean(), crs: grid.crs,
    scale: grid.scale, tileScale: grid.tileScale
  }).map(function(f) {
    return ee.Feature(null, f.toDictionary()).set({site_id: SITE_ID, tahun: year});
  }));

  // Per-scene coverage over the campus, including missing portions of a scene.
  var campusScenes = season.filterBounds(campus);
  var rows = campusScenes.toList(campusScenes.size().max(1)).map(function(item) {
    var img = ee.Image(item);
    var coverage = img.select('LST').mask().unmask(0, false).reduceRegion({
      reducer: ee.Reducer.mean(), geometry: campus, crs: grid.crs,
      scale: grid.scale, tileScale: grid.tileScale
    }).get('LST');
    return ee.Feature(null, {site_id: SITE_ID, tahun: year,
      scene_id: img.get('LANDSAT_PRODUCT_ID'), date: img.date().format('YYYY-MM-dd'),
      campus_valid_fraction: coverage});
  });
  manifests.push(ee.FeatureCollection(rows));
});

Export.table.toDrive({collection: ee.FeatureCollection(annual).flatten(),
  description: SITE_ID + '_common_lst', fileFormat: 'CSV',
  selectors: ['site_id', 'tahun', 'zona', 'LST', 'NDVI', 'NDBI', 'EMIS', 'valid_fraction']});
Export.table.toDrive({collection: ee.FeatureCollection(manifests).flatten(),
  description: SITE_ID + '_scene_manifest', fileFormat: 'CSV',
  selectors: ['site_id', 'tahun', 'scene_id', 'date', 'campus_valid_fraction']});

Map.centerObject(campus, SITE_ID === 'h5_quincy2' ? 17 : 14);
Map.setOptions('SATELLITE');
function outline(region, color, label) {
  var features = ee.FeatureCollection([ee.Feature(region)]);
  Map.addLayer(features.style({color: color, fillColor: '00000000', width: 2}), {}, label);
}
outline(campus, '00e5ff', 'Digitized campus');
outline(roofs, 'ff3b30', 'Roof annotations');
if (SITE_ID === 'h5_quincy2') {
  var naip = ee.ImageCollection('USDA/NAIP/DOQQ').filterBounds(campus);
  [2015, 2016, 2017, 2019].forEach(function(year) {
    var imagery = naip.filterDate(year + '-01-01', (year + 1) + '-01-01');
    print('NAIP ' + year, imagery.aggregate_array('system:index'));
    imagery.size().evaluate(function(count) {
      if (count) Map.addLayer(imagery.mosaic().select(['R', 'G', 'B']),
        {min: 0, max: 255}, 'NAIP ' + year, false);
    });
  });
}
