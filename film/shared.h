struct Model {
    float4 base;     // xyz | family
    float4 matrix;   // XY affine 2 x 2, row major
    float4 bound;    // sphere in world
    float4 meta;     // vertical scale | cos | sin | variation
    float4 move;     // animation parameters
};
struct Frame {
    float4 eye;     // centre xyz, clock time s
    float4 right;   // xyz, tan(vfov/2)
    float4 up;      // xyz, reserved
    float4 front;   // xyz, horizontal to vertical ratio
    float4 sun;     // direction, light intensity multiplier
    float4 weather; // rain, snow, golden hour, blue hour
    float4 season;  // flowers, autumn, overcast, ground wetness
    float4 film;    // exposure, cloud bank, horizon atmosphere, wind
};
struct View {
    Frame f;
    float4 pix;     // jitter xy in NDC, pass number, samples
    float4 sx;
    float4 sy;
    float4 sz;
    float4 focus;    // metres-to-shadow transform for the local cascade
    float4 tune;    // reflection flag, low preview mode, frame counter, reflection height
};
