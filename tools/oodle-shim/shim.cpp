// Envoltorio con la firma de OodleLZ_Decompress sobre el descompresor abierto ooz.
#include <cstddef>
#include <cstdint>
int Kraken_Decompress(const unsigned char* src, size_t src_len, unsigned char* dst, size_t dst_len);
extern "C" __declspec(dllexport) size_t OodleLZ_Decompress(const void* comp, size_t compLen, void* raw, size_t rawLen,
    int, int, int, void*, size_t, void*, void*, void*, size_t, int)
{
    int r = Kraken_Decompress((const unsigned char*)comp, compLen, (unsigned char*)raw, rawLen);
    return r < 0 ? 0 : (size_t)r;
}
