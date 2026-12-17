# SketchUp 2021+: arma el mueble desde el archivo de triangulos de mob_lib.export_d5 (sin importar DAE,
# que cuelga SketchUp 2022 con mallas grandes) y guarda el .skp.
# Uso en la Consola Ruby (con un modelo NUEVO abierto):
#   $MOB_CFG='C:/.../_scripts/mob_cfg.txt'; load 'C:/.../scripts/tris_a_skp.rb'
# mob_cfg.txt: MOB_TRIS, MOB_SKP, MOB_NAME, MOB_LOG (KEY=valor)
cfg_path = (defined?($MOB_CFG) && $MOB_CFG) ? $MOB_CFG : File.join(File.dirname(__FILE__), 'mob_cfg.txt')
File.readlines(cfg_path, encoding: 'bom|utf-8').each do |l|
  k, v = l.strip.split('=', 2); ENV[k] = v if k && v
end
UI.start_timer(1, false) do
  log = File.open(ENV['MOB_LOG'], 'w'); log.sync = true
  t0 = Time.now
  model = Sketchup.active_model
  begin
    # Seguridad: solo trabaja en un modelo sin guardar (el de plantilla); nunca borra un proyecto.
    raise "El modelo activo ya es un archivo guardado (#{model.path}). Abrir un modelo nuevo y repetir." unless model.path.to_s.empty?
    model.start_operation('MOB armado', true)
    model.entities.to_a.each { |e| e.erase! if e.valid? } # figura de escala de la plantilla
    model.definitions.purge_unused
    model.options['UnitsOptions']['LengthUnit'] = 3 # cm
    mats = {}; objs = []; cur = nil; sub = nil
    File.foreach(ENV['MOB_TRIS'], encoding: 'utf-8') do |line|
      if line.start_with?('T ')
        sub << line[2..-1].split(' ').map!(&:to_f)
      else
        a = line.chomp.split("\t")
        case a[0]
        when 'M'
          m = model.materials[a[1]] || model.materials.add(a[1])
          rgb = a[2].split(' ').map(&:to_i)
          if a[3] && !a[3].empty? && File.exist?(a[3])
            m.texture = a[3]; m.texture.size = 10
          else
            m.color = Sketchup::Color.new(*rgb)
          end
          mats[a[1]] = m
        when 'O' then cur = { name: a[1], subs: [] }; objs << cur
        when 'S' then sub = []; cur[:subs] << [a[1], sub]
        end
      end
    end
    log.puts "leido objs=#{objs.length} t=#{(Time.now - t0).round(1)}s"
    defn = model.definitions.add(ENV['MOB_NAME'])
    key = ->(pts, q) { pts.map { |p| [(p.x * q).round, (p.y * q).round, (p.z * q).round] }.sort }
    nfaces = 0; miss = 0
    objs.each do |o|
      g = defn.entities.add_group; g.name = o[:name]
      o[:subs].each do |matname, tris|
        mat = mats[matname]
        mesh = Geom::PolygonMesh.new(tris.length * 3, tris.length)
        fine = {}; coarse = {}
        tris.each do |t|
          p = [Geom::Point3d.new(t[0], t[1], t[2]), Geom::Point3d.new(t[5], t[6], t[7]), Geom::Point3d.new(t[10], t[11], t[12])]
          begin
            mesh.add_polygon(p)
          rescue
            next
          end
          d = [p[0], [t[3], t[4]], p[1], [t[8], t[9]], p[2], [t[13], t[14]]]
          fine[key.call(p, 50)] = d; coarse[key.call(p, 8)] = d
        end
        before = g.entities.grep(Sketchup::Face)
        g.entities.add_faces_from_mesh(mesh, 0, mat, mat)
        newf = g.entities.grep(Sketchup::Face) - before
        textured = mat && mat.texture
        newf.each do |f|
          nfaces += 1
          next unless textured
          pts = f.vertices.map(&:position)
          d = fine[key.call(pts, 50)] || coarse[key.call(pts, 8)]
          if d
            begin
              f.position_material(mat, d, true); f.position_material(mat, d, false)
            rescue
              miss += 1
            end
          else
            miss += 1
          end
        end
      end
      g.entities.grep(Sketchup::Edge).each do |e| # suavizado por angulo
        fs = e.faces
        next unless fs.length == 2
        if fs[0].normal.angle_between(fs[1].normal) < 40.degrees
          e.soft = true; e.smooth = true
        end
      end
    end
    log.puts "caras=#{nfaces} sin_uv=#{miss} t=#{(Time.now - t0).round(1)}s"
    inst = model.entities.add_instance(defn, Geom::Transformation.new)
    inst.name = ENV['MOB_NAME']
    inst.layer = model.layers['Mobiliario'] || model.layers.add('Mobiliario')
    model.commit_operation
    model.materials.purge_unused
    bb = inst.bounds # SketchUp: width=X, height=Y, depth=Z
    log.puts "size_cm=#{[bb.width.to_cm, bb.height.to_cm, bb.depth.to_cm].map { |v| v.round(1) }.inspect}"
    v = model.active_view
    v.camera = Sketchup::Camera.new([60, -75, 45], [0, 0, 14], [0, 0, 1]); v.zoom_extents
    saved = (model.save(ENV['MOB_SKP'], Sketchup::Model::VERSION_2021) rescue model.save(ENV['MOB_SKP']))
    log.puts "saved=#{saved} t=#{(Time.now - t0).round(1)}s"
    # marca el .skp como listo en entrega/manifest.json (lo lee scripts/entregas.py)
    man = File.join(File.dirname(ENV['MOB_SKP']), 'manifest.json')
    if saved && File.exist?(man)
      require 'json'
      data = JSON.parse(File.read(man, encoding: 'utf-8'))
      data['archivos'].each { |a| a['estado'] = 'listo' if a['formato'] == 'skp' }
      File.write(man, JSON.pretty_generate(data), encoding: 'utf-8')
    end
    prev = File.join(File.dirname(File.dirname(ENV['MOB_SKP'])), 'previews')
    Dir.mkdir(prev) unless Dir.exist?(prev)
    img = File.join(prev, File.basename(ENV['MOB_SKP']).sub(/\.skp\z/i, '_vista_skp.png'))
    v.write_image(filename: img, width: 1600, height: 1000, antialias: true) rescue nil
  rescue => e
    model.abort_operation rescue nil
    log.puts "ERROR #{e.message}\n#{e.backtrace.first(5).join("\n")}"
  ensure
    log.close
    puts File.read(ENV['MOB_LOG'])
  end
end
