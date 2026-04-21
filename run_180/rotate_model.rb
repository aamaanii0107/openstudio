
require 'openstudio'
vt    = OpenStudio::OSVersion::VersionTranslator.new
model = vt.loadModel(OpenStudio::Path.new('in.osm')).get
building = model.getBuilding
building.setNorthAxis(180)
model.save(OpenStudio::Path.new('in.osm'), true)
puts "Rotation to 180 deg saved."
