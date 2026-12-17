// SDR code values, after the title's tonemapping. A common RGB gain
// preserves hue and leaves black at zero. The peak bounds the output.
float3 ham_sdr_curve(float3 rgb)
{
    float peak = saturate(max(rgb.r, max(rgb.g, rgb.b)));
    float low = 1.0f - peak;
    low *= low;
    float gain = 1.0f + 0.75f * low * low - 0.05f * smoothstep(0.55f, 1.0f, peak);
    return rgb * gain;
}

// Additional lift rolls off before the highlights. Keep a common gain
// across channels, including at the dark end of a saturated gradient.
float3 ham_sdr_clear(float3 rgb)
{
    float peak = saturate(max(rgb.r, max(rgb.g, rgb.b)));
    float low = 1.0f - peak;
    low *= low;
    return ham_sdr_curve(rgb) + rgb * (0.95f * low * low);
}

// Blend along diagonal edges only. Axis-aligned lines and flat patches
// should not lose contrast. The factor never exceeds 0.42.
float ham_edge_mix(float2 gradient)
{
    float2 g = abs(gradient);
    return 0.42f * smoothstep(0.025f, 0.14f, min(g.x, g.y));
}

// Suppress only blue-violet outliers near less saturated surfaces.
// Do not assume the final SDR plane contains a water/material mask.
float ham_violet(float3 c)
{
    float excess = c.b - max(c.r, c.g);
    return smoothstep(0.055f, 0.23f, excess)
        * smoothstep(-0.075f, 0.015f, c.r - c.g)
        * smoothstep(0.10f, 0.28f, c.b);
}

float3 ham_shore(float3 c, float3 l, float3 r, float3 t, float3 b)
{
    float3 weights = float3(0.2126f, 0.7152f, 0.0722f);
    float3 avg = (l + r + t + b) * 0.25f;
    float2 gradient = float2(dot(r-l, weights), dot(b-t, weights));
    // Mild diagonal AA. Leave straight edges and fine stripes intact.
    float3 rgb = lerp(c, avg, 0.65f * ham_edge_mix(gradient));
    float violet = ham_violet(c);
    [branch] if (violet > 0.0f) {
        float4 support = 1.0f - float4(ham_violet(l), ham_violet(r), ham_violet(t), ham_violet(b));
        float count = dot(support, float4(1,1,1,1));
        float3 ref = (l*support.x + r*support.y + t*support.z + b*support.w) / max(count, 0.001f);
        float3 chroma = ref - dot(ref, weights);
        float3 target = saturate(dot(rgb, weights) + chroma);
        rgb = lerp(rgb, target, 0.88f * violet * smoothstep(0.6f, 2.0f, count));
    }
    return ham_sdr_curve(rgb);
}
