require('dotenv').config();

const express = require('express');
const mongoose = require('mongoose');
const axios = require('axios');
const path = require('path');
const KeplerData = require('./models/KeplerData');
const { spawn } = require('child_process');

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.set('view engine', 'ejs');
app.set('views', path.join(__dirname, 'views'));
app.use(express.static('public'));
app.use(express.urlencoded({ extended: true }));
app.use(express.json());

const mongoose = require('mongoose');

// Your Atlas connection string (replace with your actual credentials)
const connectDB = async () => {
    try {
        const conn = await mongoose.connect(process.env.MONGODB_ATLAS_URI, {
            useNewUrlParser: true,
            useUnifiedTopology: true,
        });
        
        console.log(`✅ MongoDB Atlas Connected: ${conn.connection.host}`);
        console.log(`📊 Database: ${conn.connection.name}`);
        
    } catch (error) {
        console.error('❌ Atlas connection error:', error.message);
        process.exit(1);
    }
};

connectDB();

// Routes
app.get('/', async (req, res) => {
    try {
        const keplerData = await KeplerData.find().limit(50);
        res.render('index', { keplerData, message: null });
    } catch (error) {
        res.render('index', { keplerData: [], message: 'Error loading data' });
    }
});

app.get('/search', async (req, res) => {
    const query = req.query.q;
    if (!query) {
        return res.redirect('/');
    }
    
    try {
        const keplerData = await KeplerData.find({
            $or: [
                { kepler_name: new RegExp(query, 'i') },
                { kepoi_name: new RegExp(query, 'i') }
            ]
        });
        res.render('index', { keplerData, message: null, searchQuery: query });
    } catch (error) {
        res.render('index', { keplerData: [], message: 'Error searching' });
    }
});

app.get('/detail/:slug', async (req, res) => {
    try {
        const data = await KeplerData.findOne({ slug: req.params.slug });
        if (!data) {
            return res.status(404).render('error', { message: 'Kepler object not found' });
        }
        res.render('detail', { data });
    } catch (error) {
        res.status(500).render('error', { message: 'Error loading details' });
    }
});

app.post('/fetch-image/:id', async (req, res) => {
    try {
        const data = await KeplerData.findById(req.params.id);
        if (!data) {
            return res.status(404).json({ error: 'Not found' });
        }

        // MAST API call to get Kepler images
        const mastUrl = `https://mast.stsci.edu/api/v0/invoke_vestrial`;
        const params = {
            page: 'MastSearch',
            service: 'Mast.Caom.Filtered',
            params: {
                columns: '*',
                filters: [
                    {
                        paramName: 'obs_collection',
                        values: ['Kepler']
                    },
                    {
                        paramName: 'object_name',
                        values: [data.kepler_name || data.kepoi_name]
                    }
                ]
            },
            format: 'json'
        };

        const response = await axios.post(mastUrl, params);
        const imageData = response.data;

        // Update database with image info
        data.image_url = imageData.data && imageData.data.length > 0 ? 
                       imageData.data[0].dataURL : null;
        data.image_saved = true;
        await data.save();

        res.json({ 
            success: true, 
            image_url: data.image_url,
            message: 'Image fetched and saved successfully'
        });
    } catch (error) {
        console.error('MAST API Error:', error);
        res.status(500).json({ error: 'Failed to fetch image' });
    }
});

app.post('/predict/:id', async (req, res) => {
    try {
        const data = await KeplerData.findById(req.params.id);
        if (!data) {
            return res.status(404).json({ error: 'Not found' });
        }

        // Call Python ML model for prediction
        const pythonProcess = spawn('python', ['ml_model/predict.py', data._id.toString()]);
        
        let predictionResult = '';
        pythonProcess.stdout.on('data', (data) => {
            predictionResult += data.toString();
        });

        pythonProcess.on('close', async (code) => {
            if (code === 0) {
                try {
                    const result = JSON.parse(predictionResult);
                    data.prediction = result.prediction;
                    data.confidence = result.confidence;
                    await data.save();
                    
                    res.json({ 
                        success: true, 
                        prediction: result.prediction,
                        confidence: result.confidence
                    });
                } catch (parseError) {
                    res.status(500).json({ error: 'Prediction failed' });
                }
            } else {
                res.status(500).json({ error: 'Prediction failed' });
            }
        });

    } catch (error) {
        res.status(500).json({ error: 'Prediction failed' });
    }
});

app.listen(PORT, () => {
    console.log(`Server running on http://localhost:${PORT}`);
});