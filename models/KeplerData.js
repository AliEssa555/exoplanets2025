const mongoose = require('mongoose');

const keplerSchema = new mongoose.Schema({
    kepid: String,
    kepoi_name: String,
    kepler_name: { 
        type: String, 
        unique: true,
        sparse: true 
    },
    koi_disposition: String,
    koi_pdisposition: String,
    koi_score: Number,
    koi_period: Number,
    koi_period_err1: Number,
    koi_period_err2: Number,
    koi_time0bk: Number,
    koi_impact: Number,
    koi_duration: Number,
    koi_depth: Number,
    koi_prad: Number,
    koi_teq: Number,
    koi_insol: Number,
    koi_model_snr: Number,
    koi_steff: Number,
    koi_slogg: Number,
    koi_srad: Number,
    ra: Number,
    dec: Number,
    koi_kepmag: Number,
    slug: String,
    image_url: String,
    image_saved: { type: Boolean, default: false },
    prediction: String,
    confidence: Number,
    created_at: { type: Date, default: Date.now }
});

// Create slug from kepler_name
keplerSchema.pre('save', function(next) {
    if (this.kepler_name) {
        this.slug = this.kepler_name.toLowerCase().replace(/ /g, '-');
    }
    next();
});

module.exports = mongoose.model('KeplerData', keplerSchema);