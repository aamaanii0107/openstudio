
require 'openstudio'
vt    = OpenStudio::OSVersion::VersionTranslator.new
model = vt.loadModel(OpenStudio::Path.new('in.osm')).get
building = model.getBuilding
building.setNorthAxis(270)
model.save(OpenStudio::Path.new('in.osm'), true)
puts "Rotation to 270 deg saved."
