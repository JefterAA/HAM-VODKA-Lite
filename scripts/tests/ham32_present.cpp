// Exercise the presentation shaders with a synthetic 1080p image. No window or title.
#include <d3d11.h>
#include <d3dcompiler.h>
#include <wrl/client.h>
#include <cmath>
#include <iostream>
#include <vector>
#include <algorithm>
#include <chrono>

using Microsoft::WRL::ComPtr;
#define CHECK(call) do { if (FAILED(call)) { std::cerr << #call << " failed\n"; return 1; } } while (0)

int main() {
    constexpr UINT width = 1920, height = 1080;
    ComPtr<ID3D11Device> device;
    ComPtr<ID3D11DeviceContext> ctx;
    CHECK(D3D11CreateDevice(nullptr, D3D_DRIVER_TYPE_HARDWARE, nullptr, 0, nullptr, 0,
                            D3D11_SDK_VERSION, &device, nullptr, &ctx));
    ComPtr<ID3DBlob> v, p;
    CHECK(D3DReadFileToBlob(L"target/ham32/corner-5_0.cso", &v));
    CHECK(D3DReadFileToBlob(L"target/ham32/texel-5_0.cso", &p));
    ComPtr<ID3D11VertexShader> vs;
    ComPtr<ID3D11PixelShader> ps;
    CHECK(device->CreateVertexShader(v->GetBufferPointer(), v->GetBufferSize(), nullptr, &vs));
    CHECK(device->CreatePixelShader(p->GetBufferPointer(), p->GetBufferSize(), nullptr, &ps));
    std::vector<UINT> pixels(width * height);
    for (UINT y = 0; y < height; ++y) {
        for (UINT x = 0; x < width; ++x) {
            UINT value = x < 128 ? 0 : x < 256 ? 26 : x < 384 ? 255 :
                         x < 448 + y ? 40 : 200;
            pixels[y * width + x] = 0xff000000u | value * 0x10101u;
        }
    }
    // Linear, flat water / foliage / sky / violet controls, then a thin fringe.
    const UINT fields[] = {0xff946848u, 0xff265e37u, 0xffdcaa84u, 0xffd24665u};
    for (UINT y=0; y<height; ++y) {
        for (UINT x=1580; x<width; ++x) {
            UINT band = (x-1580)/85;
            pixels[y*width+x] = fields[band];
            if (x == 1620 || x == 1705) pixels[y*width+x] = fields[3];
        }
    }
    std::vector<UINT> reference(width*height);
    D3D11_TEXTURE2D_DESC desc{width, height, 1, 1, DXGI_FORMAT_R8G8B8A8_UNORM,
                              {1, 0}, D3D11_USAGE_DEFAULT, D3D11_BIND_SHADER_RESOURCE, 0, 0};
    D3D11_SUBRESOURCE_DATA data{pixels.data(), width * 4, 0};
    ComPtr<ID3D11Texture2D> input, output, staging;
    CHECK(device->CreateTexture2D(&desc, &data, &input));
    desc.BindFlags = D3D11_BIND_RENDER_TARGET;
    CHECK(device->CreateTexture2D(&desc, nullptr, &output));
    desc.BindFlags = 0;
    desc.Usage = D3D11_USAGE_STAGING;
    desc.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
    CHECK(device->CreateTexture2D(&desc, nullptr, &staging));
    ComPtr<ID3D11ShaderResourceView> srv;
    ComPtr<ID3D11RenderTargetView> rtv;
    CHECK(device->CreateShaderResourceView(input.Get(), nullptr, &srv));
    CHECK(device->CreateRenderTargetView(output.Get(), nullptr, &rtv));
    D3D11_SAMPLER_DESC sampler{};
    sampler.Filter = D3D11_FILTER_MIN_MAG_MIP_LINEAR;
    sampler.AddressU = sampler.AddressV = sampler.AddressW = D3D11_TEXTURE_ADDRESS_CLAMP;
    sampler.ComparisonFunc = D3D11_COMPARISON_NEVER;
    ComPtr<ID3D11SamplerState> stretch;
    CHECK(device->CreateSamplerState(&sampler, &stretch));
    D3D11_VIEWPORT viewport{0, 0, float(width), float(height), 0, 1};
    ctx->RSSetViewports(1, &viewport);
    ctx->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    ctx->OMSetRenderTargets(1, rtv.GetAddressOf(), nullptr);
    ctx->VSSetShader(vs.Get(), nullptr, 0);
    ctx->PSSetShader(ps.Get(), nullptr, 0);
    ctx->PSSetShaderResources(0, 1, srv.GetAddressOf());
    ctx->PSSetSamplers(0, 1, stretch.GetAddressOf());
    for (UINT flag : {0u, 8u, 32u}) {
        UINT values[4]{0, flag, 0, 0};
        D3D11_BUFFER_DESC cb{16, D3D11_USAGE_DEFAULT, D3D11_BIND_CONSTANT_BUFFER, 0, 0, 0};
        D3D11_SUBRESOURCE_DATA init{values, 0, 0};
        ComPtr<ID3D11Buffer> params;
        CHECK(device->CreateBuffer(&cb, &init, &params));
        ctx->PSSetConstantBuffers(0, 1, params.GetAddressOf());
        ctx->Draw(3, 0);
        // Time only the shader draws, excluding CPU readback and presentation.
        if (flag) {
            ComPtr<ID3D11Query> begin, end, clock;
            D3D11_QUERY_DESC q{D3D11_QUERY_TIMESTAMP, 0};
            CHECK(device->CreateQuery(&q, &begin));
            CHECK(device->CreateQuery(&q, &end));
            q.Query = D3D11_QUERY_TIMESTAMP_DISJOINT;
            CHECK(device->CreateQuery(&q, &clock));
            auto result = [&](ID3D11Query* query, void* dataOut, UINT bytes) {
                const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(5);
                while (std::chrono::steady_clock::now() < deadline) {
                    const auto hr = ctx->GetData(query, dataOut, bytes, 0);
                    if (hr != S_FALSE) return hr == S_OK;
                    Sleep(1);
                }
                return false;
            };
            std::vector<double> samples;
            constexpr int draws = 16;
            for (int rep = 0; rep < 35; ++rep) {
                ctx->Begin(clock.Get());
                ctx->End(begin.Get());
                for (int draw = 0; draw < draws; ++draw) ctx->Draw(3, 0);
                ctx->End(end.Get());
                ctx->End(clock.Get());
                D3D11_QUERY_DATA_TIMESTAMP_DISJOINT freq{};
                UINT64 a = 0, b = 0;
                if (!result(clock.Get(), &freq, sizeof(freq)) ||
                    !result(begin.Get(), &a, sizeof(a)) || !result(end.Get(), &b, sizeof(b))) return 3;
                if (rep >= 3 && !freq.Disjoint && freq.Frequency && b > a)
                    samples.push_back(double(b-a) * 1000.0 / double(freq.Frequency) / draws);
            }
            if (samples.size() < 24) return 4;
            std::sort(samples.begin(), samples.end());
            std::cout << "flag " << flag << " samples " << samples.size() << " median_ms "
                      << samples[samples.size()/2] << " p95_ms " << samples[(95*samples.size()-1)/100] << '\n';
        }
        ctx->CopyResource(staging.Get(), output.Get());
        D3D11_MAPPED_SUBRESOURCE map{};
        CHECK(ctx->Map(staging.Get(), 0, D3D11_MAP_READ, 0, &map));
        UINT failures = 0, softened = 0, fringe = 0, flat = 0;
        for (UINT y = 0; y < height; ++y) {
            const auto row = reinterpret_cast<const UINT*>(static_cast<const BYTE*>(map.pData) + y * map.RowPitch);
            for (UINT x = 0; x < width; ++x) {
                if (flag == 8) reference[y*width+x]=row[x];
                if (x >= 1578) {
                    if (flag == 32) {
                        const UINT old = reference[y*width+x];
                        const UINT now = row[x];
                        if (x == 1620 || x == 1705) {
                            auto excess = [](UINT v) {return int((v>>16)&255)-int((v>>8)&255);};
                            if (excess(now) > excess(old)/2) ++failures;
                            ++fringe;
                        } else if (x>1582 && ((x-1580)%85)>3 && ((x-1580)%85)<81) {
                            if (old != now) ++failures;
                            ++flat;
                        }
                        if ((now >> 24) != 255) ++failures;
                    }
                    continue;
                }
                UINT inputValue = pixels[y * width + x] & 255;
                UINT got = row[x] & 255;
                if (row[x] != (0xff000000u | got * 0x10101u)) ++failures;
                if (!flag && got != inputValue) ++failures;
                if (!flag) continue;
                if (x < 128 && got != 0) ++failures;
                if (x >= 128 && x < 256 && std::abs(int(got) - (39)) > 1) ++failures;
                if (x >= 256 && x < 384 && std::abs(int(got) - 242) > 1) ++failures;
                if (flag == 32 && x >= 384) {
                    bool nearEdge = std::abs(int(x) - int(448 + y)) <= 2;
                    if (got > 70 && got < 185) {
                        if (!nearEdge) ++failures;
                        ++softened;
                    }
                }
            }
        }
        ctx->Unmap(staging.Get(), 0);
        std::cout << "flag " << flag << " softened " << softened << " fringe " << fringe << " flat " << flat << " failures " << failures << '\n';
        if (failures || (flag == 32 && (softened != 2 * height - 2 || fringe != 2 * height || flat == 0))) return 2;
    }
    return 0;
}
