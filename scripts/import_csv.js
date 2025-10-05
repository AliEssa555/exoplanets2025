require('dotenv').config();
const mongoose = require('mongoose');
const fs = require('fs');
const csv = require('csv-parser');
const KeplerData = require('../models/KeplerData');

// Connect to Atlas
mongoose.connect(process.env.MONGODB_ATLAS_URI);

const results = [];

fs.createReadStream('cumulative_2025.10.05_10.49.52.csv')
    .pipe(csv({ skipLines: 0 }))
    .on('data', (data) => {
        // Clean and transform data (same as before)
        const cleanData = {};
        Object.keys(data).forEach(key => {
            const cleanKey = key.replace('# ', '').trim();
            let value = data[key];
            
            if (value && !isNaN(value) && value !== '') {
                value = parseFloat(value);
            } else if (value === '') {
                value = null;
            }
            
            cleanData[cleanKey] = value;
        });
        results.push(cleanData);
    })
    .on('end', async () => {
        console.log(`Imported ${results.length} records`);
        
        try {
            await KeplerData.deleteMany({});
            await KeplerData.insertMany(results);
            console.log('✅ Data imported successfully to MongoDB Atlas!');
            mongoose.connection.close();
        } catch (error) {
            console.error('❌ Import error:', error);
            mongoose.connection.close();
        }
    });