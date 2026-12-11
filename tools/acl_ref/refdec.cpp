// Descompresor de referencia: <bloque.acl.bin> <salida.f32>  ->  por muestra y hueso: qx qy qz qw tx ty tz
#include <acl/algorithm/uniformly_sampled/decoder.h>
#include <acl/decompression/default_output_writer.h>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <malloc.h>
using namespace acl;
struct Writer : OutputWriter
{
	float* out;
	void write_bone_rotation(uint16_t b, const Quat_32& q) { float* o = out + b * 7; o[0] = quat_get_x(q); o[1] = quat_get_y(q); o[2] = quat_get_z(q); o[3] = quat_get_w(q); }
	void write_bone_translation(uint16_t b, const Vector4_32& v) { float* o = out + b * 7 + 4; o[0] = vector_get_x(v); o[1] = vector_get_y(v); o[2] = vector_get_z(v); }
};
int main(int argc, char** argv)
{
	if (argc != 3) return 2;
	FILE* f = fopen(argv[1], "rb"); if (!f) return 3;
	fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
	void* buf = _aligned_malloc(n + 64, 16); if (fread(buf, 1, n, f) != (size_t)n) return 4; fclose(f);
	const CompressedClip* clip = reinterpret_cast<const CompressedClip*>(buf);
	const ClipHeader& h = get_clip_header(*clip);
	uniformly_sampled::DecompressionContext<uniformly_sampled::DebugDecompressionSettings> ctx;
	ctx.initialize(*clip);
	std::vector<float> pose(h.num_bones * 7, 0.0f);
	Writer w; w.out = pose.data();
	FILE* o = fopen(argv[2], "wb"); if (!o) return 5;
	for (uint32_t s = 0; s < h.num_samples; ++s)
	{
		ctx.seek(float(s) / float(h.sample_rate), SampleRoundingPolicy::Nearest);
		ctx.decompress_pose(w);
		fwrite(pose.data(), sizeof(float), pose.size(), o);
	}
	fclose(o);
	return 0;
}
