# Office glass

These are PC material previews, rendered with OpenGL on Intel UHD from the actual packed meshes. Run `py Tools/city/glass_preview.py` from the repository root with Pillow, NumPy and ModernGL. The test arranges office shells around a six-face capture, changes the eye position and repeats at night. It uses a separate preview shader. These pictures are not Unity screenshots or phone measurements.

[Day, east](day0.jpg) · [Day, west](day1.jpg) · [Night, east](night0.jpg) · [Night, west](night1.jpg)

The office and skyscraper meshes supplied by the owner are exterior shells. The flat daytime and nighttime artwork was generated for this project. Each tile spans eight panes and four storeys. The linear Surface map packs metallic into red, perceptual roughness into green and the coated glass area into blue. The frame uses 0.78 metallic and 0.44 roughness. Glass uses 0.11 and 0.135. Each shell shares one material. There are no rooms or lights behind the texture.

The two lines in CityRoad.shader route the existing office and tower UV1 profiles through the same shading function as the supplied shells. Housing, roof and shop profiles remain on their existing path. Medium and High capture the neighbourhood in a shared 64 or 128 pixel cubemap per face. Double buffering keeps the previous result readable while the next capture is updated one face at a time. Translation over 48 metres or a day/night change requests a refresh with a two second minimum interval. View direction changes sample the existing capture immediately. A district probe approximates reflections, particularly close to corners. Lite and Low use the skyline in the artwork.

DirectX Shader Compiler passed the vertex and pixel stages for the two shaders with the installed Universal Render Pipeline includes. Unity's standalone C# compiler passed the runtime and editor assemblies. Editor batch mode stopped before import with no valid Unity Editor license (198). Check probe orientation, quality changes, shader variants, phone timings and city draw order in Unity before marking this checked.
