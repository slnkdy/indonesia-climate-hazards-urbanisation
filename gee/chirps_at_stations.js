// Wettest day (Rx1day) and total rainfall of every year, 1987 to 2014, in the CHIRPS cell of each station.
// Run in the Earth Engine Code Editor and open the link that it prints.

// SACA&D number, longitude, latitude
var stations = [
  [7, 98.889, 1.556],
  [10, 104.532, 0.923],
  [15, 102.333, -0.35],
  [16, 104.579, -0.479],
  [23, 105.183, -5.247],
  [27, 117.567, 3.333],
  [30, 109.3, 1.767],
  [38, 116.894, -1.268],
  [43, 114.763, -3.442],
  [44, 116.217, -3.4],
  [45, 106.567, -6.3],
  [46, 106.656, -6.126],
  [48, 112.787, -7.38],
  [49, 125.528, 3.683],
  [50, 124.926, 1.549],
  [51, 120.8, 1.017],
  [54, 122.772, -1.039],
  [57, 120.367, -2.55],
  [60, 115.167, -8.749],
  [67, 122.967, -8.267],
  [69, 120.302, -9.669],
  [70, 123.671, -10.172],
  [74, 127.381, 0.831],
  [76, 131.121, -0.926],
  [78, 136.108, -1.19],
  [81, 126.977, -3.143],
  [85, 140.516, -2.577],
  [86, 127.083, -3.25],
  [87, 128.883, -3.35],
  [88, 128.089, -3.71],
  [89, 129.9, -4.533],
  [93, 132.75, -5.683],
  [95, 124.567, -8.217],
  [96, 140.418, -8.52],
  [103, 112.717, -7.217],
  [105, 122.417, -4.082],
  [106, 119.42, -5.11],
  [109, 108.267, -6.75],
  [110, 109.15, -6.85],
  [111, 109.017, -7.733],
  [113, 112.633, -5.85],
  [115, 113.967, -7.05],
  [116, 114.383, -8.217],
  [120, 130.833, -3.8],
  [133, 110.417, -6.967],
  [180, 106.85, -6.15]
];
var points = ee.FeatureCollection(stations.map(function(s) {
  return ee.Feature(ee.Geometry.Point([s[1], s[2]]), {sacad_id: s[0]});
}));
var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY').select('precipitation');

// Stations on the coast can fall in an empty sea cell. Those take the mean of the cells next to it.
function fill(image) {
  return image.unmask(image.focal_mean(1.5, 'square', 'pixels'));
}

var years = ee.ImageCollection(ee.List.sequence(1987, 2014).map(function(year) {
  year = ee.Number(year);
  var days = chirps.filterDate(ee.Date.fromYMD(year, 1, 1), ee.Date.fromYMD(year.add(1), 1, 1));
  return fill(days.max()).rename(ee.String('max_').cat(year.format('%d')))
      .addBands(fill(days.sum()).rename(ee.String('sum_').cat(year.format('%d'))));
})).toBands();

var table = years.reduceRegions({
  collection: points, reducer: ee.Reducer.first(), scale: 5566, crs: 'EPSG:4326'
});
table.getDownloadURL({
  format: 'CSV', filename: 'chirps_at_stations',
  callback: function(url, error) { print(url || error); }
});
