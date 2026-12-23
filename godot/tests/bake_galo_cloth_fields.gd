extends SceneTree
# Offline asset generator; the runtime only loads the compressed Resource.
func _initialize() -> void:
	var src := OS.get_cmdline_user_args()[0]
	var fields: Array = JSON.parse_string(FileAccess.get_file_as_string(src))
	for field in fields:
		field.data = Marshalls.base64_to_raw(field.data)
		field.origin = Vector3(field.origin[0],field.origin[1],field.origin[2])
		field.dims = Vector3i(field.dims[0],field.dims[1],field.dims[2])
	var resource := Resource.new()
	resource.set_meta("fields",fields)
	var result := ResourceSaver.save(resource,"res://assets/galo-cloth-fields.res",ResourceSaver.FLAG_COMPRESS)
	assert(result==OK)
	print("Baked three collision fields from approved V3 geometry.")
	quit()
